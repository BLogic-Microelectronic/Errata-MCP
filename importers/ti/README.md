# Texas Instruments data

`data/ti/mspm0g/` is written from TI's errata PDF through a generator script
that is kept outside the repository. The PDF was read through a web text
extractor; no importer script ships yet.

## MSPM0G3x0x, MSPM0G1x0x (SLAZ742)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ742, MSPM0G3x0x, MSPM0G1x0x, MSPM0G3x0x-Q1 Microcontrollers Errata | H (2026-08-31) | 87 |

- One record per advisory. `vendor_ref` and `source.section` are the advisory
  id (`ADC_ERR_01`); record ids are `ti-mspm0g-<peripheral>-<advisory>`.
- Silicon revisions B, C and D read 1, 2 and 3 in `DEVICEID.VERSION`
  (section 5.1, Table 5-1). The revision map uses raw values.
- Affected revisions come from Table 1-1. Two records keep them in
  `unverified_fields`: SYSPLL_ERR_01 (two marks whose columns the text extract
  does not show; recorded as B and C) and PMCU_ERR_06 (described in the
  advisory section but missing from the table; recorded as B, C and D).
- GPIO_ERR_03 affects only debugging and is listed for B and C.
- The -Q1 automotive parts share the part-number prefix, so the patterns
  `MSPM0G3x0x` and `MSPM0G1x0x` match them too.
- Peripheral names: CPU cache and prefetch errata use `cache`, BSL and SYSCTL
  use `system` (clock-related SYSCTL errata use `clock`), CLK, SYSOSC, SYSPLL
  and FCC use `clock`, IOMUX uses `gpio`, PMCU and PWREN use `power`, UART
  uses `usart`, VREF uses `vrefbuf` and WWDT uses `watchdog`. MATHACL got its
  own key, `mathacl`.

## MSPM0L110x, MSPM0L13xx (SLAZ741)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ741, MSPM0L110x, MSPM0L13xx Microcontrollers Errata | E (2026-07-30) | 80 |

- Same record layout as SLAZ742: ids `ti-mspm0l-<peripheral>-<advisory>`,
  `vendor_ref` and `source.section` the advisory id.
- Each summary was written from SLAZ741E's own text. Many advisories share ids
  and wording with SLAZ742; where the text differs (ADC_ERR_05, GPIO_ERR_06,
  SYSOSC_ERR_04, I2C_ERR_04) the record follows SLAZ741E.
- Revisions C and D both read 1 (section 6.1, Table 6-1); the revision map
  says so and resolving the value 1 alone returns no revision. SLAZ741E does
  not name the register, so `id_source` (DEVICEID.VERSION, the name SLAZ742
  uses) is unverified.
- ADC_ERR_04 and FLASH_ERR_04 have one mark in the table whose column the text
  extract does not show; the sheet says they no longer affect the device. They
  are recorded for C, fixed in D, with revisions unverified.
- PMCU_ERR_01 and PMCU_ERR_02 are listed under the GPIO module (PA2/ROSC pin)
  and use `gpio`; PMCU_ERR_03, PMCU_ERR_13 and SYSCTL_ERR_11 (brown-out and
  wake-up) use `power`.

## MSPM0C1103, MSPM0C1104, MSPS003F3, MSPS003F4 (SLAZ753)

| Document | Revision (date) | Records |
| --- | --- | --- |
| SLAZ753, MSPM0C1103, MSPM0C1104, MSPM0C1103-Q1, MSPM0C1104-Q1, MSPS003F3, MSPS003F4 Microcontrollers Errata | D (2026-07-30) | 55 |

- Part patterns `MSPM0C110x` and `MSPS003Fx`; the -Q1 parts match by prefix.
- The functional table has a single "Rev B, C, D" column that marks every
  advisory. Revisions B, C and D read 0x1, 0x2 and 0x3 (section 5.1,
  Table 5-1); as on MSPM0L, `id_source` is unverified.
- Fifty-one advisories have the same text as in SLAZ741E and reuse those
  summaries after both were read. ADC_ERR_09 (offset calibration), CLK_ERR_02,
  GPIO_ERR_09 and SYSCTL_ERR_07 are new.
- GPIO_ERR_03 is also in the debug-only table under "Rev A, C, D", though the
  sheet knows no revision A, so its revisions are unverified.
