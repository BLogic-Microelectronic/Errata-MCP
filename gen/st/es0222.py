"""Draft ES0222 (STM32F401xB/C) records from the ES0182 records after reading
both sheets side by side. Run from the repo root; writes the data file."""
import copy, sys, yaml

SRC = "data/st/stm32f4/errata-es0182.yaml"
DOC = sys.argv[1] if len(sys.argv) > 1 else "ES0222"
CFG = {
    "ES0222": dict(rev="9", date="2025-02-25", parts=["STM32F401xB", "STM32F401xC"], tag="401bc",
                   title="STM32F401xB and STM32F401xC device errata",
                   url="https://www.st.com/resource/en/errata_sheet/es0222-stm32f401xb-and-stm32f401xc-device-errata-stmicroelectronics.pdf",
                   chips="STM32F401xB/STM32F401xC", count=67),
    "ES0299": dict(rev="6", date="2025-02-25", parts=["STM32F401xD", "STM32F401xE"], tag="401de",
                   title="STM32F401xD and STM32F401xE device errata",
                   url="https://www.st.com/resource/en/errata_sheet/es0299-stm32f401xd-and-stm32f401xe-device-errata-stmicroelectronics.pdf",
                   chips="STM32F401xD/STM32F401xE", count=66),
    "ES0287": dict(rev="6", date="2025-02-25", parts=["STM32F411xC", "STM32F411xE"], tag="411",
                   title="STM32F411xC/xE device errata",
                   url="https://www.st.com/resource/en/errata_sheet/es0287-stm32f411xcxe-device-errata-stmicroelectronics.pdf",
                   chips="STM32F411xC/STM32F411xE", count=65, revs=["A", "1", "2"], skip={"2.8.6"}),
}[DOC]
SKIP = CFG.get("skip", set()) | ({"2.2.16"} if DOC != "ES0222" else set())
OUT = f"data/st/stm32f4/errata-{DOC.lower()}.yaml"
# ES0222 section -> ES0182 section (same erratum, text read in both sheets)
MAP = {
    "2.1.1": "2.1.1", "2.1.2": "2.1.2", "2.1.3": "2.1.3",
    "2.2.1": "2.2.3", "2.2.2": "2.2.4", "2.2.3": "2.2.5", "2.2.4": "2.2.6",
    "2.2.5": "2.2.7", "2.2.6": "2.2.12", "2.2.7": "2.2.13", "2.2.8": "2.2.15",
    "2.2.9": "2.2.17", "2.2.10": "2.2.18", "2.2.11": "2.2.19", "2.2.12": "2.2.20",
    "2.3.1": "2.4.1", "2.3.2": "2.4.2", "2.3.3": "2.4.4", "2.3.4": "2.4.5", "2.3.5": "2.4.6",
    "2.4.1": "2.5.1", "2.5.1": "2.6.1", "2.5.2": "2.6.2",
    "2.6.1": "2.7.1", "2.6.3": "2.7.3", "2.6.4": "2.7.4",
    **{f"2.7.{i}": f"2.8.{i}" for i in range(1, 5)},
    **{f"2.8.{i}": f"2.9.{i}" for i in range(1, 7)},
    **{f"2.9.{i}": f"2.10.{i}" for i in range(1, 7)},
    **{f"2.10.{i}": f"2.11.{i}" for i in range(1, 10)},
    **{f"2.11.{i}": f"2.12.{i}" for i in range(1, 7)},
    **{f"2.12.{i}": f"2.14.{i}" for i in range(1, 7)},
}
SOURCE = {
    "document_id": DOC,
    "document_revision": CFG["rev"],
    "date": CFG["date"],
    "title": CFG["title"],
    "url": CFG["url"],
}
PARTS = CFG["parts"]
REVS = CFG.get("revs", ["A", "1", "Z"])

NEW = [
    {
        "section": "2.2.13", "peripheral": "gpio", "slug": "pb5-vin-above-vdd",
        "title": "PB5 input voltage above VDD causes a leakage current",
        "description_summary": "Applying a voltage above VDD to PB5 makes an I/O leakage current flow that the sheet says can shorten the product's lifetime.",
        "trigger_conditions": ["Input voltage on PB5 higher than VDD"],
        "workaround": {"status": "available", "summary": "Keep the voltage on PB5 at or below VDD; the pad then has no functional limitation."},
        "detectability": "documentation_only", "impact": "hardware_damage",
        "tags": ["pb5", "five-volt-tolerance", "leakage"],
    },
    {
        "section": "2.2.14", "peripheral": "gpio", "slug": "pa0-vin-above-vdd-standby",
        "title": "PA0 input voltage above VDD in Standby causes a leakage current",
        "description_summary": "In Standby mode, a voltage above VDD on PA0 makes an I/O leakage current flow that the sheet says can shorten the product's lifetime. Outside Standby, PA0 stays 5 V tolerant as the datasheet specifies.",
        "trigger_conditions": ["Device in Standby mode", "Input voltage on PA0 higher than VDD"],
        "workaround": {"status": "available", "summary": "Keep the voltage on PA0 at or below VDD while the device is in Standby, or do not use Standby mode."},
        "detectability": "documentation_only", "impact": "hardware_damage",
        "tags": ["pa0", "standby", "five-volt-tolerance", "leakage"],
    },
    {
        "section": "2.2.15", "peripheral": "gpio", "slug": "ph1-not-gpio-hse-bypass",
        "title": "PH1 cannot be used as a GPIO in HSE bypass mode",
        "description_summary": "When HSE is bypassed and an external clock drives the chip, PH1 cannot serve as a general-purpose I/O.",
        "trigger_conditions": ["HSE bypass with an external clock", "PH1 needed as a GPIO"],
        "workaround": {"status": "none", "summary": "The sheet gives no workaround; plan the pinout without PH1 as a GPIO in HSE bypass."},
        "detectability": "static", "impact": "functional",
        "tags": ["ph1", "hse-bypass", "pinout"],
    },
    {
        "section": "2.2.16", "peripheral": "power", "slug": "pb11-floating-extra-current",
        "title": "Unbonded PB11 pad adds current draw on UFQFPN48, LQFP64 and LQFP100",
        "description_summary": "On the UFQFPN48, LQFP64 and LQFP100 packages the PB11 pad is not bonded to a pin and stays a floating input, which can raise the supply current. WLCSP49 and UFBGA100 are not affected.",
        "trigger_conditions": ["UFQFPN48, LQFP64 or LQFP100 package", "PB11 left in its reset (floating input) state"],
        "workaround": {
            "status": "available",
            "summary": "Configure the unbonded PB11 pad by software so it no longer floats.",
            "steps": ["Set PB11 as a push-pull output and write 0 to its GPIOx_ODR bit, or", "set PB11 to analog mode."],
        },
        "detectability": "static", "impact": "performance",
        "tags": ["pb11", "package", "power-consumption", "low-power"],
    },
]

def main():
    old = {r["source"]["section"]: r for r in yaml.safe_load(open(SRC))["records"]}
    out = []
    for sec, osec in MAP.items():
        if sec in SKIP:
            continue
        r = copy.deepcopy(old[osec])
        slug = r["id"].split("-", 3)[3]
        r["id"] = f"st-stm32f4-{CFG['tag']}-{slug}"
        r["part_numbers"] = PARTS
        r["affected_silicon_revisions"] = REVS
        r["source"] = {**SOURCE, "section": sec}
        out.append(r)
    for n in NEW:
        n = dict(n)
        sec, slug = n.pop("section"), n.pop("slug")
        if sec in SKIP:
            continue  # only ES0222 has the PB11 erratum
        r = {"id": f"st-stm32f4-{CFG['tag']}-{n['peripheral']}-{slug}", "vendor": "st", "family": "stm32f4",
             "part_numbers": PARTS, "affected_silicon_revisions": REVS, "fixed_in_revision": None}
        r.update({k: n[k] for k in ("peripheral", "title", "description_summary", "trigger_conditions", "workaround", "detectability")})
        if "impact" in n:
            r["impact"] = n["impact"]
        r["source"] = {**SOURCE, "section": sec}
        r["tags"] = n["tags"]
        out.append(r)
    out.sort(key=lambda r: tuple(int(x) for x in r["source"]["section"].split(".")))
    # 2.2.10: ES0222 names LQFP/UFQFPN as affected but its avoidance note names WLCSP/UFBGA.
    for r in out:
        if r["source"]["section"] == "2.2.10":
            r["description_summary"] = ("Transitions on PC13, as input or output, can make the LSE crystal oscillator run at a wrong "
                "frequency; LSE bypass with an external clock is not affected. The sheet names LQFP and UFQFPN packages as "
                "affected, while its advice to avoid toggling PC13 names WLCSP and UFBGA; read the section for your package.")
            r["unverified_fields"] = ["trigger_conditions"]
    head = f"""# {CFG['chips']} errata from ST {DOC} Rev {CFG['rev']} ({CFG['date']}).
# Summaries are our own words; read the cited section before relying on them.
# The document's text was read through a web text extractor, not the PDF itself.
# Affected revisions come from the document's summary table (Table 3): every
# limitation applies to revisions {", ".join(REVS[:-1])} and {REVS[-1]}. The TIM documentation erratum
# (2.6.2, Table 4) is not a device limitation and has no record.
# Where {DOC} and ES0182 describe the same erratum, the summary written for
# ES0182 was reused after reading both sections; each record cites {DOC}.
# {DOC} lists DAC (2.5), QUADSPI and FSMC (in 2.2.11) items as printed; this
# file records them as the sheet gives them and does not check the datasheet.
"""
    body = yaml.safe_dump({"schema_version": "0.2", "kind": "errata", "records": out}, sort_keys=False, width=100, allow_unicode=True)
    open(OUT, "w").write(head + body)
    assert len(out) == CFG["count"], len(out)
    print(len(out), "records")

main()
