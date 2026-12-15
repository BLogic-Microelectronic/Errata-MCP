"""The query layer on the bundled data (data/espressif/...).

These tests check behaviour that matters on real names: ESP32 series that share
a prefix, ESP-IDF's MXX revision value, and peripheral synonyms. They are
skipped when the data is not present on this branch. The STM32 part checks only
how the query layer reads the core workstream's data/st files.
"""

import pytest
from mcp.server.mcpserver.exceptions import ToolError
from mcu_errata_mcp.core import load_dataset
from mcu_errata_mcp.query import (
    make_query_tools,
    resolve_chip,
    resolve_revision,
)


@pytest.fixture(scope="module")
def real():
    ds = load_dataset()
    if not any(c.vendor == "espressif" for c in ds.chips()):
        pytest.skip("no Espressif data on this branch")
    return ds


@pytest.mark.parametrize(
    "query,family",
    [
        ("ESP32", "esp32"),
        ("esp32", "esp32"),
        ("ESP32-D0WD-V3", "esp32"),
        ("ESP32-S3", "esp32s3"),
        ("esp32s3", "esp32s3"),
        ("ESP32-S3-WROOM-1", "esp32s3"),
        ("ESP32-C3", "esp32c3"),
        ("esp32c3", "esp32c3"),
        ("ESP32-S2", "esp32s2"),
        ("esp32s2", "esp32s2"),
        ("ESP32-S2-SOLO-2", "esp32s2"),
        ("ESP32-C6", "esp32c6"),
        ("esp32c6", "esp32c6"),
        ("ESP32-H2", "esp32h2"),
        ("esp32h2", "esp32h2"),
        ("ESP32-P4", "esp32p4"),
        ("esp32p4", "esp32p4"),
        ("ESP32-C5", "esp32c5"),
        ("esp32c5", "esp32c5"),
        ("ESP32-C61", "esp32c61"),
        ("esp32c61", "esp32c61"),
        ("ESP32-S31", "esp32s31"),
        ("esp32s31", "esp32s31"),
        ("ESP32-C2", "esp32c2"),
        ("esp32c2", "esp32c2"),
        ("ESP8684", "esp32c2"),
    ],
)
def test_espressif_names(real, query, family):
    assert resolve_chip(real, query).family == family


def test_esp_idf_revision_value(real):
    esp32 = resolve_chip(real, "ESP32")
    assert resolve_revision(real, esp32, 301).name == "v3.1"
    assert resolve_revision(real, esp32, "v3.0").name == "v3.0"


def test_uart_on_esp32_v3_includes_related_cpu_errata(real):
    out = make_query_tools(real)["check_before_coding"](
        chip="ESP32", peripheral="uart", silicon_revision="301"
    )
    refs = [e.get("vendor_ref") for e in out["errata"]]
    assert "UART-3.17" in refs  # the UART erratum itself
    assert "CPU-3.21" in refs  # FIFO read interrupted -> bus hang, tagged uart
    assert all("docs.espressif.com" in e["source_url"] for e in out["errata"])


def test_can_finds_twai_and_revision_filters(real):
    tools = make_query_tools(real)
    out = tools["check_before_coding"](
        chip="ESP32", peripheral="can", silicon_revision="v3.1"
    )
    assert out["count"] >= 10 and all(e["peripheral"] == "can" for e in out["errata"])
    old = tools["check_before_coding"](
        chip="ESP32", peripheral="core", silicon_revision="v3.1"
    )
    assert any(
        r["fixed_in_revision"] == "v1.0" for r in old["not_affecting_this_revision"]
    )


def test_adc2_dma_on_c3_and_s3_have_chip_specific_workarounds(real):
    tools = make_query_tools(real)
    c3 = tools["check_before_coding"](chip="ESP32-C3", peripheral="adc")
    s3 = tools["check_before_coding"](chip="ESP32-S3", peripheral="adc")
    c3_adc2 = next(e for e in c3["errata"] if e["vendor_ref"] == "ADC-183")
    s3_adc2 = next(e for e in s3["errata"] if e["vendor_ref"] == "ADC-183")
    assert "ADC1" in c3_adc2["workaround"]["summary"]
    assert "RTC controller" in s3_adc2["workaround"]["summary"]


def test_h2_v1_2_fixes_adc_errata_but_not_pcnt_or_ecdsa(real):
    tools = make_query_tools(real)
    old = tools["check_before_coding"](
        chip="ESP32-H2", peripheral="adc", silicon_revision="v0.1"
    )
    assert {e["vendor_ref"] for e in old["errata"]} == {"ADC-7227", "ADC-1477"}
    new = tools["check_before_coding"](
        chip="ESP32-H2", peripheral="adc", silicon_revision=102
    )
    assert new["silicon_revision"] == "v1.2" and new["count"] == 0
    pcnt = tools["check_before_coding"](
        chip="ESP32-H2", peripheral="pulse_counter", silicon_revision="v1.2"
    )
    assert [e["vendor_ref"] for e in pcnt["errata"]] == ["PCNT-249"]
    crypto = tools["check_before_coding"](
        chip="esp32h2", peripheral="crypto", silicon_revision="v1.2"
    )
    assert {e["vendor_ref"] for e in crypto["errata"]} == {"ECDSA_DS-836"}


def test_p4_v3_1_drops_mspi_errata_but_keeps_apm_and_power(real):
    tools = make_query_tools(real)
    v30 = tools["check_before_coding"](
        chip="ESP32-P4", peripheral="psram", silicon_revision="v3.0"
    )
    # MSPI-749 and APM-560 are flash/APM errata that also name PSRAM.
    assert {e["vendor_ref"] for e in v30["errata"]} == {
        "MSPI-749",
        "MSPI-750",
        "MSPI-751",
        "APM-560",
    }
    v31 = tools["check_before_coding"](
        chip="ESP32-P4", peripheral="psram", silicon_revision=301
    )
    assert v31["silicon_revision"] == "v3.1" and v31["count"] == 0
    apm = tools["check_before_coding"](
        chip="esp32p4", peripheral="pms", silicon_revision="v3.2"
    )
    assert [e["vendor_ref"] for e in apm["errata"]] == ["APM-885"]
    power = tools["check_before_coding"](
        chip="ESP32-P4", peripheral="power", silicon_revision="v3.2"
    )
    assert [e["vendor_ref"] for e in power["errata"]] == ["ANALOG-898"]


def test_s31_sdc_erratum_is_a_security_issue(real):
    # SDC-892: the Secure Debug Controller accepts invalid ECDSA signatures.
    check = make_query_tools(real)["check_before_coding"]
    out = check(chip="ESP32-S31", peripheral="debug", silicon_revision="v0.0")
    assert [(e["vendor_ref"], e["impact"]) for e in out["errata"]] == [
        ("SDC-892", "security")
    ]
    # "esp32s31" must not be read as ESP32-S3.
    assert check(chip="esp32s31", peripheral="rng")["chip"]["family"] == "esp32s31"


def test_c61_psram_erratum_has_no_fix_yet(real):
    check = make_query_tools(real)["check_before_coding"]
    out = check(chip="ESP32-C61", peripheral="psram", silicon_revision="v1.0")
    assert [e["vendor_ref"] for e in out["errata"]] == ["CPU-718"]
    assert out["errata"][0]["fixed_in_revision"] is None
    # "esp32c61" must not be read as ESP32-C6.
    assert check(chip="esp32c61", peripheral="psram")["chip"]["family"] == "esp32c61"


def test_c5_v1_2_fixes_psram_but_not_ecdsa_bypass(real):
    tools = make_query_tools(real)
    old = tools["check_before_coding"](
        chip="ESP32-C5", peripheral="psram", silicon_revision="v1.0"
    )
    assert [e["vendor_ref"] for e in old["errata"]] == ["CPU-718"]
    new = tools["check_before_coding"](
        chip="esp32c5", peripheral="psram", silicon_revision=102
    )
    assert new["silicon_revision"] == "v1.2" and new["count"] == 0
    crypto = tools["check_before_coding"](
        chip="ESP32-C5", peripheral="crypto", silicon_revision="v1.2"
    )
    assert [e["vendor_ref"] for e in crypto["errata"]] == ["ECC-833"]
    # SRAM-436: "Fixed in hardware starting from chip revision v1.2".
    power = tools["check_before_coding"](
        chip="ESP32-C5", peripheral="power", silicon_revision="v1.2"
    )
    assert power["count"] == 0
    assert [r["fixed_in_revision"] for r in power["not_affecting_this_revision"]] == [
        "v1.2"
    ]


def test_c6_adc_dma_erratum_is_fixed_in_v0_2(real):
    tools = make_query_tools(real)
    old = tools["check_before_coding"](
        chip="ESP32-C6", peripheral="adc", silicon_revision="v0.1"
    )
    assert {e["vendor_ref"] for e in old["errata"]} >= {"ADC-305", "ADC-1477"}
    new = tools["check_before_coding"](
        chip="ESP32-C6", peripheral="adc", silicon_revision="v0.2"
    )
    assert not {e["vendor_ref"] for e in new["errata"]} & {"ADC-305", "ADC-1477"}


@pytest.mark.parametrize("query", ["bod", "brown out", "BOD reset loop"])
def test_brownout_words_find_the_brownout_erratum(real, query):
    search = make_query_tools(real)["search_errata"]
    top = search(query=query, chip="ESP32")["results"][0]["id"]
    assert top == "espressif-esp32-reset-brownout-reset-no-boot"


def test_spi_flash_as_two_words_finds_flash_errata(real):
    search = make_query_tools(real)["search_errata"]
    two_words = [r["id"] for r in search(query="spi flash", chip="ESP32")["results"]]
    one_word = [r["id"] for r in search(query="flash", chip="ESP32")["results"]]
    assert two_words and set(two_words) == set(one_word)


def test_search_by_vendor_number_and_symptom(real):
    search = make_query_tools(real)["search_errata"]
    assert search(query="GPIO-3.14")["results"][0]["vendor_ref"] == "GPIO-3.14"
    top = [r["id"] for r in search(query="psram cache", chip="ESP32")["results"][:3]]
    assert any("psram" in i for i in top)


def test_usb_otg_partial_batches_on_s3_v02(real):
    out = make_query_tools(real)["check_before_coding"](
        chip="ESP32-S3", peripheral="usb", silicon_revision="v0.2"
    )
    usb = next(e for e in out["errata"] if e["vendor_ref"] == "USBOTG-4289")
    assert usb["partially_affected_at_this_revision"] is True
    assert "2219" in usb["partially_affected_note"]


def test_esp_idf_handled_workaround_is_reported(real):
    out = make_query_tools(real)["check_before_coding"](
        chip="ESP32-S3", peripheral="lcd"
    )
    lcd = next(e for e in out["errata"] if e["vendor_ref"] == "LCD-239")
    assert lcd["workaround"]["handled_by"][0]["component"] == "esp-idf"


@pytest.mark.parametrize("query", ["ESP32-C2", "ESP32-C2-MINI-1", "esp32c2", "ESP8684"])
def test_esp32_c2_is_not_answered_with_esp32_errata(real, query):
    out = make_query_tools(real)["check_before_coding"](chip=query, peripheral="rmt")
    assert [e["vendor_ref"] for e in out["errata"]] == ["RMT-897"]
    assert "ESP32-C2" in out["errata"][0]["workaround"]["steps"][1]


def test_c2_40mhz_crystal_is_fixed_in_v1_1(real):
    tools = make_query_tools(real)
    old = tools["check_before_coding"](
        chip="ESP32-C2", peripheral="clock", silicon_revision="v1.0"
    )
    assert [e["vendor_ref"] for e in old["errata"]] == ["XTAL-5948"]
    new = tools["check_before_coding"](
        chip="ESP32-C2", peripheral="clock", silicon_revision="v1.1"
    )
    assert new["count"] == 0
    assert [e["id"] for e in new["not_affecting_this_revision"]] == [
        "espressif-esp32c2-clock-40mhz-crystal-unreliable"
    ]


def test_permanent_damage_ranks_first_on_s3(real):
    out = make_query_tools(real)["check_before_coding"](
        chip="ESP32-S3", peripheral="power"
    )
    assert out["errata"][0]["vendor_ref"] == "ANALOG-160"
    assert out["errata"][0]["impact"] == "hardware_damage"


def test_esp32_map_excludes_esp32_c2(real):
    assert "ESP32-C2" in resolve_chip(real, "ESP32").revision_map.excluded_part_prefixes


# --------------------------------------------------------------------------- #
# STM32F405/407 (data/st, core workstream). Checks only how the query layer
# reads that data, not the data itself.
# --------------------------------------------------------------------------- #


@pytest.fixture(scope="module")
def st():
    ds = load_dataset()
    if not any(c.vendor == "st" for c in ds.chips()):
        pytest.skip("no ST data on this branch")
    return ds


@pytest.mark.parametrize("query", ["STM32F407VGT6", "STM32F405RG", "stm32f407"])
def test_stm32f405_407_names(st, query):
    assert resolve_chip(st, query).family == "stm32f4"


@pytest.mark.parametrize("query", ["STM32F4", "STM32F437IG", "STM32F439ZI"])
def test_other_stm32f4_parts_are_not_answered(st, query):
    with pytest.raises(ToolError, match="unknown chip"):
        make_query_tools(st)["check_before_coding"](chip=query, peripheral="adc")


def test_stm32_revision_by_letter_and_rev_id(st):
    info = resolve_chip(st, "STM32F407VG")
    by_letter = resolve_revision(st, info, "Z")
    assert resolve_revision(st, info, by_letter.id_value).name == "Z"


def test_stm32_revision_sharing_a_rev_id_says_so(st):
    out = make_query_tools(st)["check_before_coding"](
        chip="STM32F407VG", peripheral="i2c", silicon_revision="4"
    )
    assert out["silicon_revision"] == "4"
    assert not any("revision map unverified_fields" in n for n in out["notes"])
    assert any(n.startswith("Revision 4:") and "revision Y" in n for n in out["notes"])


def test_stm32_shared_rev_id_answers_for_both_revisions(st):
    tools = make_query_tools(st)
    out = tools["check_before_coding"](
        chip="STM32F407VG", peripheral="i2c", silicon_revision="0x101F"
    )
    assert out["silicon_revision"] == "5 or 6"
    assert any("revisions 5 and 6" in n and "same errata" in n for n in out["notes"])
    by_name = tools["check_before_coding"](
        chip="STM32F407VG", peripheral="i2c", silicon_revision="6"
    )
    assert [e["id"] for e in out["errata"]] == [e["id"] for e in by_name["errata"]]


def test_stm32_i2c_search_stays_on_i2c(st):
    out = make_query_tools(st)["search_errata"](query="I2C analog filter")
    assert out["count"] >= 1
    results = out["results"]
    # The best match is an I2C record. A record filed under another peripheral
    # may appear only if it is about the I2C filter itself: ST files the
    # STM32F071/F072 erratum where SPI2 and TIM15 inputs pass through the I2C
    # input filter under GPIO (A-011).
    assert results[0]["peripheral"] == "i2c"
    for r in results:
        if r["peripheral"] != "i2c":
            assert "i2c" in r["id"] and "filter" in r["id"], r["id"]


@pytest.mark.parametrize(
    ("query", "chip"), [("ES0182 2.10.3", None), ("2.10.3", "STM32F407VG")]
)
def test_stm32_lookup_by_es0182_section(st, query, chip):
    out = make_query_tools(st)["search_errata"](query=query, chip=chip)
    assert out["count"] == 1 and out["results"][0]["peripheral"] == "i2c"


@pytest.mark.parametrize("word", ["interrupt", "interrupts", "isr", "irq"])
def test_interrupt_words_find_interrupt_errata_on_both_vendors(real, word):
    tools = make_query_tools(real)
    esp = tools["check_before_coding"](chip="ESP32", peripheral=word)
    refs = {e.get("vendor_ref") for e in esp["errata"]}
    assert {"GPIO-3.14", "TWAI-3.13.4", "UART-3.17"} <= refs
    st = tools["check_before_coding"](chip="STM32F407VG", peripheral=word)
    ids = {e["id"] for e in st["errata"]}
    assert "st-stm32f4-core-store-before-exception-return" in ids


@pytest.mark.parametrize("word", ["sleep", "deep sleep", "deep_sleep", "light sleep"])
def test_sleep_words_find_both_sleep_modes(real, word):
    out = make_query_tools(real)["check_before_coding"](chip="ESP32", peripheral=word)
    refs = {e.get("vendor_ref") for e in out["errata"]}
    # deep-sleep wake (RES-3.1, ULP-3.19) and light-sleep (RTC-126) errata
    assert {"RES-3.1", "ULP-3.19", "RTC-126"} <= refs


def test_chip_named_in_search_query_filters_results(real):
    search = make_query_tools(real)["search_errata"]
    out = search(query="ESP32 psram")
    assert out["chip"]["family"] == "esp32"
    assert {e.get("vendor_ref") for e in out["results"]} >= {"CPU-3.2", "CPU-3.9"}
    assert all(e["id"].startswith("espressif-esp32-") for e in out["results"])
    assert any("only errata for that chip" in n for n in out["notes"])
    # The part number in the query narrows the group as the chip argument does:
    # the STM32F405 has no Ethernet MAC, so the F407-only errata do not apply.
    assert search(query="stm32f405rg ethernet")["count"] == 0
    assert search(query="stm32f407vg ethernet")["count"] > 0


def test_c2_in_search_query_narrows_to_c2(real):
    out = make_query_tools(real)["search_errata"](query="ESP32-C2 crystal")
    assert [r["id"] for r in out["results"]] == [
        "espressif-esp32c2-clock-40mhz-crystal-unreliable"
    ]


@pytest.mark.parametrize(
    "query,note",
    [("esp32 vs esp32-s3 psram", "several chips"), ("stm32wb55 dma", "unknown chip")],
)
def test_unclear_chip_in_search_query_searches_every_chip(real, query, note):
    out = make_query_tools(real)["search_errata"](query=query)
    assert out["chip"] is None and out["count"] > 0
    assert any(note in n for n in out["notes"])


def test_can_as_an_english_word_does_not_match_prose(real):
    search = make_query_tools(real)["search_errata"]
    out = search(query="can bus off", limit=50)
    assert out["count"] > 0 and out["results"][0]["peripheral"] == "can"
    # Any other record is there for its other words, not for "can" in its prose.
    others = {e["id"] for e in out["results"] if e["peripheral"] != "can"}
    assert others <= {e["id"] for e in search(query="bus off", limit=50)["results"]}
    # As a modal verb it does not hide the real subject of the query.
    refs = {
        e.get("vendor_ref") for e in search(query="the read can hang uart")["results"]
    }
    assert "CPU-3.21" in refs


@pytest.mark.parametrize(
    "chip,name,read_as,ref",
    [
        ("ESP32-S3", "adc_continuous", ["adc"], "ADC-183"),
        ("ESP32", "esp_sleep", ["power"], "RES-3.1"),
        ("ESP32", "esp_psram", ["psram"], "CPU-3.2"),
        ("ESP32", "driver/uart", ["usart"], "UART-3.17"),
        ("ESP32", "spi_flash_mmap", ["spi", "flash"], "WDT-3.15"),
    ],
)
def test_compound_peripheral_names_are_read_part_by_part(
    real, chip, name, read_as, ref
):
    out = make_query_tools(real)["check_before_coding"](chip=chip, peripheral=name)
    assert out["peripheral_read_as"] == read_as
    assert ref in {e.get("vendor_ref") for e in out["errata"]}
    assert any("was read as" in n for n in out["notes"])


@pytest.mark.parametrize("name", ["twai", "deep sleep", "gptimer", "esp_pm_lock"])
def test_known_or_partly_known_names(real, name):
    out = make_query_tools(real)["check_before_coding"](chip="ESP32", peripheral=name)
    assert ("peripheral_read_as" in out) == (name == "esp_pm_lock")


def test_unknown_compound_name_matches_nothing(real):
    out = make_query_tools(real)["check_before_coding"](
        chip="ESP32", peripheral="foo_bar"
    )
    assert out["count"] == 0 and "peripheral_read_as" not in out


@pytest.mark.parametrize(
    "query,first",
    [("uart_read_bytes fifo", "UART-3.17"), ("adc_continuous restart", "ADC-270")],
)
def test_search_reads_esp_idf_function_names(real, query, first):
    out = make_query_tools(real)["search_errata"](query=query)
    assert out["results"][0].get("vendor_ref") == first


@pytest.mark.parametrize(
    "chip,text,name",
    [
        ("ESP32", "Chip is ESP32-D0WD-V3 (revision v3.1)", "v3.1"),
        ("ESP32-S3", "Chip is ESP32-S3 (QFN56) (revision v0.2)", "v0.2"),
    ],
)
def test_revision_read_from_esptool_output(real, chip, text, name):
    assert resolve_revision(real, resolve_chip(real, chip), text).name == name


@pytest.mark.parametrize("text", ["v3.0 or v3.1", "Chip is ESP32 (revision v2.0)"])
def test_revision_text_with_no_single_known_version_is_rejected(real, text):
    from mcu_errata_mcp.core import UnknownRevisionError

    with pytest.raises(UnknownRevisionError):
        resolve_revision(real, resolve_chip(real, "ESP32"), text)


def test_empty_peripheral_is_an_error_that_lists_peripherals(real):
    with pytest.raises(ToolError, match="Peripherals with errata on this chip: .*can"):
        make_query_tools(real)["check_before_coding"](chip="ESP32", peripheral=" ")


def test_symptom_search_points_to_uart_errata_it_left_out(real):
    """'data lost' is in none of the UART FIFO errata, but they may be the cause."""
    out = make_query_tools(real)["search_errata"](query="ESP32 uart data lost")
    shown = {r["id"] for r in out["results"]}
    note = next(n for n in out["notes"] if "more errata for 'uart'" in n)
    assert "espressif-esp32-usart-fifo-cnt-wrong-after-interrupted-read" in note
    assert "espressif-esp32-usart-fifo-cnt-wrong-after-interrupted-read" not in shown
