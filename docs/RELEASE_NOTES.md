# Taxora release notes (item 16.3)

> Superseded historical snapshot. For current implementation status, D: drive paths,
> encrypted launch mode, and the verified test count, use the repository-root
> [RELEASE_NOTES.md](../RELEASE_NOTES.md) and [COMPLETION_CHECKLIST.md](../COMPLETION_CHECKLIST.md).

Status of this document: snapshot written while other sessions were still building in the shared folder `P:\AI Projects\Taxora-Workspaces\claude-cycle13`. It reflects the state of `COMPLETION_CHECKLIST.md` and `PROGRESS.md` at the time it was written. It is not a release declaration. Items 16.1 (Windows desktop startup test) and 16.2 (installer with version number) are TODO, so no installable release exists.

Scope limits stated in the source files:
- Coverage is partial. `PROGRESS.md` records "partial 2024 federal Form 1120-H arithmetic with filing blocked" and "no complete return". Nothing is filing-ready.
- No real taxpayer data is used. Encryption at rest is TODO (13.2), so the storage layer is synthetic-only.
- No government PDF printing, e-file transport, or signature workflow exists.

## Evidence recorded in PROGRESS.md

Test results and source hashes below are copied from `PROGRESS.md` only. Where `PROGRESS.md` truncates a hash (written with `...`), the truncated form is kept and marked.

| Evidence | Result (as recorded) | Source |
|---|---|---|
| Foundation core suite | 35 tests passed, 0.149 s | PROGRESS.md, "Verified root result" |
| Reviewed core additions | 41 tests passed, 0.223 s | PROGRESS.md, "Reviewed core additions" |
| JSON contract correction | 42 core tests passed, 0.186 s | PROGRESS.md, "JSON export" |
| UI-session behaviour tests | 25 passed, 0.031 s | PROGRESS.md, "UI and storage evidence" |
| Client foundation, integrated | 42 core, 36 session tests, 0 failures; 131 native-window checks passed | PROGRESS.md, "Native client preparation" |
| Storage v1 real-file suites | 23-case and 24-case runs both exited 1 (one harness failure and one cleanup error); the replacement focused test passed (1 test, 529.131 s) | PROGRESS.md, "Client worktree integration" and "Client integration and verified concurrency correction" |
| Storage v2 final | 42 v2, 42 core, 36 session tests passed | PROGRESS.md, 2026-12-01 "independently versioned return storage" |
| Aera full suite (claude-prod-fixes) | 13949 passed, 488 skipped, 0 failed | PROGRESS.md, "2026-12-04 Bonus depreciation 2025 and Aera full suite" |
| Offline development bundle | 743 passing tests | PROGRESS.md, "Individual workpaper development" |
| Cameron OpenTaxEngine supplemental run | Exit 1: two expectation failures and one bracket mismatch (evaluation only, not a Taxora test) | PROGRESS.md, "Native client preparation and supplemental engine checkpoint" |

Note: `PROGRESS.md` also records that the 2026-12-04 batch entries in its later sections do not each state a full-suite result. Only the per-module counts listed in the table below are recorded there.

### Source and file sha256 values recorded in PROGRESS.md

| Source file | sha256 (as recorded) |
|---|---|
| f8949.pdf (2025) | 274513891e4e281d11e14286f14b9df724c24b6030fca0f0681da64fb2e7f525 |
| f1040sd.pdf (2025) | 90564c8b7e49280363612639b804d113ebedb516c2e87c70649f29c844da1d2e |
| i1040sd.pdf | 650643a686378b7573e4f4476ee4e7c9f9bab1384314dca32dc336f7b2276002 |
| f1040s1--2025.pdf | 8dafec719f6a4716c259a2bdaca546d9bb9e262d1eabef885fe116a7327458fa |
| f1040sa--2025.pdf | c14acf3478f4c33f27ac6e8ecd9f94b6fb25b16745b341728bd27847d2ef56bb |
| f1040sse--2025.pdf | 05bc2b3e1dfca65d8c6fc6d652af4fa3736e953c6575d6e9f82590484677d347 |
| f1040sb--2025.pdf | dd1ec371... (truncated in PROGRESS.md) |
| f1040sc--2025.pdf | ddf401db... (truncated in PROGRESS.md) |
| f1040se--2025.pdf | c5e2c8fa... (truncated in PROGRESS.md) |
| f4835--2025.pdf | 8ecc6172e79daf0224b596a4a3f7cc03f481203a71a764544ecd178a939b7b5c |
| f8582--2025.pdf | d929884fe07b58aca9561aefbfe9fe2196d9e8526b4726e49460589501080537 |
| i8582--2025.pdf | 76787e11a385d1205faf70a07924cdec4efd5e66628e6f47e5316d29e6035f71 |
| i1040sca--2025.pdf | b0999b12d9dc4b13868501a9c1879011c00d2fc035f13a1391251d355a6242c8 |
| f6251--2025.pdf | 6995bfd29c6fe1b80fdc396c9c4796c7cef58a966070db0346721eae815fea3f |
| i6251--2025.pdf | b130e87362006177794ac29affd2637652cc4c8c03e54227891e2d1b9c976753 |
| f8990--2025.pdf | 60eb4a9747a67b859d3b286b21dc678e5a53ef481db38abca7de65f1cef7eaf5 |
| i8990--2025.pdf | 001d2a9c... (truncated in PROGRESS.md) |
| f3800--2025.pdf | cdfb169a69206370955214883611058e5d31ec89542e14cb7dccebdb7feef555 |
| f4797--2025.pdf | e8ab787f2caab6a5f22894e4d13585afafaefcbc59428b70e590a84ea8cf9b54 |
| f4562--2025.pdf | c05f9d1f5e26b1b21e18b0a13adbbcd3d568bb9f3ca53bd7bba7c795c7799b4a |
| f8995a--2025.pdf | 3362db81b8ef60cfaa93354858c6c92bac16e63984be0805c6479d272a6ec9aa |
| f8995--2025.pdf | 55380ad2... (truncated in PROGRESS.md) |
| i4562--2025.pdf | 5c1c95b78d557130f2afa0bd192bef352ef65e42ae6210fbc457f1c7ff086020 |
| f1120--2025.pdf | 016c7fb4042a565c23a98014b17019af7ddc89e3260dd3f926b84d6688b7be6e |
| i1120--2025.pdf | 49476a6f69a38a0fdb96fea1d66ddc936404e9b2eebb249da8e20830b0743358 |
| p915--2025.pdf | 44c4053d... (truncated in PROGRESS.md) |
| i8960.pdf | not recorded as a hash in PROGRESS.md |
| i1040sd.pdf (Capital Loss Carryover Worksheet source) | 650643a686378b7573e4f4476ee4e7c9f9bab1384314dca32dc336f7b2276002 |
| f8812.pdf (2011 revision, checked; not used for 2025) | b455b070... (truncated in PROGRESS.md) |
| Source pins for 2024 Form 1120-H | listed in `registry/source_pins.json`; hashes not restated in PROGRESS.md |

Other recorded hashes: the UI UX Pro Max archive `3290332295ff6734311751f1432c63df83f0c4c21bb438987776dd1eed1f7740`; the upstream Direct File archive `4db4c521337d97815e6faacda53518cf89430976354ba61af916a80a41d8e60b`; the offline bundle `Taxora_Development_Cycles7_8_20261201.zip` `b6c092e61cd5dfac6abc99c942f6fe3d79265dbb34142dc0e4d4b710bc4b1c58`; the storage candidate `c7e1f58b43273a8a94a1e2fd695469be13002b7f96b6e785b488ec1dd74415c7`.

## Checklist items

Status is copied from `COMPLETION_CHECKLIST.md`. "Evidence" gives what `PROGRESS.md` records. Where `PROGRESS.md` has no entry, this is stated and no test count is supplied.

### 1. Engine and rules foundation
| Item | Status | Evidence / blocker |
|---|---|---|
| 1.1 Exact money | DONE | Module `taxora/money.py`; covered by the 35-test core suite. |
| 1.2 Versioned rule packages | PARTIAL | Packages pinned for 1120-H 2025 only. |
| 1.3 Source pinning for every form and year | TODO | Not started. Blocker: complete pinning across all forms and years is not done. |
| 1.4 Single engine decision | DONE | `ARCHITECTURE.md`; recorded in PROGRESS.md 2026-12-04 batch. |
| 1.5 Dependency graph checks | DONE | `tests/test_engine.py`, 19 tests OK (PROGRESS.md 2026-12-04). |
| 1.6 Historical years 2010-2024 | TODO | Blocker: each year needs its own official form and instructions. |

### 2. Diagnostics
| Item | Status | Evidence / blocker |
|---|---|---|
| 2.1 Blocking diagnostics | PARTIAL | Only some critical issues. |
| 2.2 Diagnostic form, line and fix | PARTIAL | `taxora/diagnostics.py`, 6 tests; HOA refusals in `tests/test_hoa_diagnostics.py` (PROGRESS.md 2026-12-04: 6 tests; 64 HOA tests OK). Individual, corporate and other modules still raise plain errors. |
| 2.3 Diagnostics link to input screen | TODO | Not started. |
| 2.4 Balance-sheet and trial-balance checks | DONE | `taxora/balance_check.py`, 8 tests. |
| 2.5 Schedule L, M-1, M-2, M-3 tie-outs | DONE | Item text lists M-3 as TODO for lines beyond the tie-out: `schedule_m3.py` 6 tests, `schedule_l.py` 2 tests, `schedule_m1.py` 4 tests, `schedule_m2.py` 7 tests. Part II reconciliation line items are not built. |

### 3. Form 1120-H (2025)
| Item | Status | Evidence / blocker |
|---|---|---|
| 3.1 Lines 8-25 arithmetic | DONE | 2025 pinned. |
| 3.2 Section 528 tests | DONE | `taxora/hoa_qualification.py`. |
| 3.3 Exempt-function income | DONE | `taxora/hoa_income_classification.py`. |
| 3.4 Required attachments | DONE | `taxora/hoa_attachments.py`. |
| 3.5 Lines 21-25 support | DONE | `taxora/hoa_payments.py`. |
| 3.6 Printable line summary | PARTIAL | `taxora/hoa_print.py`; official layout TODO. |
| 3.7 Association types | DONE | `tests/test_hoa_association_types.py`. |
| 3.8 Multi-year 2024 and 2025 | DONE | Other years report unsupported. |
| 3.9 HOA user screen | TODO | Not started. |

### 4. Form 1040 and schedules
| Item | Status | Evidence / blocker |
|---|---|---|
| 4.1 Form 1040 tax chain | PARTIAL | Chain not complete. |
| 4.2 Schedules A, B, C, D, E, SE, 1 | PARTIAL | Verified against printed 2025 PDFs (hashes above). Schedule A SALT worksheet 2 tests (PROGRESS.md gives no total for Schedule A); Schedule B 7 tests; Schedule C 14 tests; Schedule E 13 tests; Form 4835 6 tests; Form 8582 10 tests; allocation 7 tests. Gaps: 8582 Part IX refused; CRD not allocated in Parts VI-VIII; MFS 8582 refused; Schedule A foreign and territorial exclusions refused. |
| 4.3 Form 8949 and Schedule D | PARTIAL | `taxora/form8949.py`, 10 tests. Printed output TODO; carryover and 4797 inputs not computed here. |
| 4.4 Schedules 2 and 3, 5329, 8960 | PARTIAL | Form 8960 lines 12-17: `taxora/niit_8960.py`, 7 tests. Schedules 2, 3 and 5329 TODO. |
| 4.5 Form 6251 AMT | PARTIAL | No-capital-gain path for 2025, `taxora/amt_6251.py`, 10 tests. Refused: capital-gain worksheet and MFS over $900,350. |
| 4.6 Social Security taxation worksheet | DONE | Pub 915 Worksheet 1, 6 tests. Worksheets 2-4 not built and refused. |
| 4.7 QBI deduction | PARTIAL | Form 8995 simplified plus 8995-A Parts II-IV, 11 tests. Refused: SSTB, patron reduction, DPAD, negative QBI carryforward. |
| 4.8 Child tax credit and education credits | TODO | UNVERIFIED, source blocked. The only pinned Form 8812 on irs.gov is the 2011 revision; the 2025 version returned 404. No 2025 amounts coded. |
| 4.9 Printable Form 1040 | TODO | Not started. |
| 4.10 Personal return user screen | TODO | Not started. |

### 5. Partnership (1065) and K-1s
| Item | Status | Evidence / blocker |
|---|---|---|
| 5.1 Allocation and outside basis | PARTIAL | `taxora/partnership_workpapers.py`, `taxora/shareholder_basis.py`. |
| 5.2 through 5.5 | TODO | Not started (chain, schedules, K-2/K-3, printing). |

### 6. S corporation (1120-S)
| Item | Status | Evidence / blocker |
|---|---|---|
| 6.1 Allocation and basis (Form 7203) | PARTIAL | `taxora/scorp_allocation.py`. |
| 6.2 through 6.4 | TODO | Not started. |

### 7. Corporate (1120)
| Item | Status | Evidence / blocker |
|---|---|---|
| 7.1 Corporate chain (Schedule J, 8990, NOL, charitable) | PARTIAL | Charitable 5 tests; NOL roll-forward 5 tests. Carryover period not in pinned text; expiry not modeled. Schedule J credits 5a-5f TODO. |
| 7.2 Full 1120 computation | PARTIAL | `taxora/form1120_chain.py`, 15 tests. Refused: Schedule J credits, AMT, other taxes, pre-2018 NOL layer. |
| 7.3 Schedules L, M-1, M-2, M-3 full tie-out | TODO | Not started as a full tie-out. |
| 7.4 Printable Form 1120 | TODO | Not started. |

### 8. Other federal returns
| Item | Status | Evidence / blocker |
|---|---|---|
| 8.1 Form 1041 | TODO | Not started. |
| 8.2 Form 990 family | TODO | Not started. |
| 8.3 Forms 706 and 709 | PARTIAL | Reviewed 2025 Form 706 Part II and Part VI Sections C-D portability/DSUE calculations flow through the desktop result bridge, plus partial 2025 Form 709 gift-tax calculation, reviewed gift splitting, and Schedule D Parts 1-3 calculation for inter vivos direct skips. Indirect-skip calculations, ETIP, historical workpapers, complete layouts, and package assembly remain incomplete. |
| 8.4 Form 1040-NR | TODO | Not started. |

### 9. Depreciation and basis
| Item | Status | Evidence / blocker |
|---|---|---|
| 9.1 MACRS tables | DONE | Verified against Pub 946 (checklist). |
| 9.2 Form 4562 Part III | DONE | Checklist. |
| 9.3 Section 179 2025 | DONE | `taxora/section179.py`, 11 tests. Other years refused. |
| 9.4 Bonus depreciation | PARTIAL | `taxora/bonus_depreciation.py`, 14 tests (PROGRESS.md 2026-12-04: 11 tests). Acquisition-date edge cases and other years TODO. |
| 9.5 Form 4797 Parts I and II | PARTIAL | `taxora/form4797.py`, 9 tests. Parts III and IV not built. |
| 9.6 Form 4562 Part V and Part VI | PARTIAL | `taxora/form4562_listed_property.py`, `taxora/form4562_amortization.py`; reviewed listed-property depreciation and month-based Part VI lines 42-44 for supported amortization categories. Passenger-auto limits, Section C, statutory elections/eligibility, special transitions, dispositions and official print remain incomplete. |

### 10. Carryforwards and limits
| Item | Status | Evidence / blocker |
|---|---|---|
| 10.1 Form 6198 and 8582 passive | DONE | `loss_limitations` (checklist). |
| 10.2 Capital loss carryforward | DONE | `taxora/capital_loss_carryover.py`, 5 tests. Other years not built. |
| 10.3 NOL carryforward by year | TODO | Not started. |
| 10.4 Form 8990 | PARTIAL | `taxora/business_interest_8990.py`, 11 tests. Pass-through amounts and carryforward schedules not built. |
| 10.5 Form 3800 | PARTIAL | `taxora/form3800.py`, 9 tests. Part III and IV credit detail not built. |

### 11. State and local
| Item | Status | Evidence / blocker |
|---|---|---|
| 11.1 Texas franchise tax | TODO | Not started. |
| 11.2 Mississippi | TODO | Not started. |
| 11.3 Louisiana | TODO | Not started. |
| 11.4 State registry | DONE | `taxora/state_registry.py`, 51 jurisdictions unsupported, 4 tests. |

### 12. Aera integration
| Item | Status | Evidence / blocker |
|---|---|---|
| 12.1 Import proposal validation | PARTIAL | `INTEGRATION_SPEC.md`: prepare_import produces review proposals only. Aera exporter contract, durable acceptance ledger and period semantics are integration gates. |
| 12.2 Trial balance mapping | DONE | `taxora/tb_mapping.py`, 3 tests. |
| 12.3 Tax-only adjustments | DONE | `taxora/tax_adjustments.py`, 4 tests. |
| 12.4 End-to-end synthetic workflow | TODO | Not started. |

### 13. Storage, backup and security
| Item | Status | Evidence / blocker |
|---|---|---|
| 13.1 Single .taxora file, revisions, autosave | PARTIAL | Storage v1 suites: see the mixed results above. Storage v2 schema is opt-in only. |
| 13.2 Encryption at rest | TODO | Blocker: decision with user (default on) not yet made. |
| 13.3 Encrypted backups and restore | TODO | Blocked by 13.2. |
| 13.4 Audit history | DONE | `taxora/audit_history.py`, 4 tests. Not persisted to the .taxora store. |

### 14. User interface
| Item | Status | Evidence / blocker |
|---|---|---|
| 14.1 Single navigation, keyboard-first, themes | TODO | Native window checks (131) cover the client preparation screen only; not the full item. |
| 14.2 Client list with sortable number | TODO | Not started. |
| 14.3 Return entry screens per form | TODO | Not started. |
| 14.4 Diagnostics panel | TODO | Not started. |
| 14.5 Print preview and print | TODO | Not started. |

### 15. Printing and packages
| Item | Status | Evidence / blocker |
|---|---|---|
| 15.1 Government, client and preparer copies | TODO | Not started. |
| 15.2 Field mapping to official PDF names | TODO | Not started. |
| 15.3 Attachments in IRS assembly order | TODO | Not started. |

### 16. Release
| Item | Status | Evidence / blocker |
|---|---|---|
| 16.1 Windows desktop startup test | TODO | PROGRESS.md records a launcher report showing "Taxora 0.1.0 foundation" on Python 3.13 (client-foundation). It is not recorded as the item's test. |
| 16.2 Installer with version number | TODO | Not started. |
| 16.3 Release notes and integration document | this document and `docs/INTEGRATION.md` | Written from the sources named in the headers. |

## Blocked items and reasons

- 4.8 (child tax credit, education credits): the 2025 Form 8812 is not reachable from the pinned source; the 2011 revision is not usable.
- 1.6 (historical years 2010-2024): requires each year's official form and instructions, which are not pinned.
- 13.2 and 13.3 (encryption, encrypted backups): a decision with the user is still pending.
- 12.4 and the Aera gates (exporter contract, acceptance ledger, period semantics, approved AJE roundtrip): listed in `INTEGRATION_SPEC.md`.
- 16.1 and 16.2 (startup test, installer): not started.
- Storage v1 real-file suites: both runs ended with a harness failure (thread-liveness assertion and a WinError 32 cleanup error). `PROGRESS.md` states that these failed runs do not establish production data loss. A focused replacement test passed. No clean full-suite rerun after promotion is recorded.
- Upstream engine builds (Telos, Filed): no completed build or calculation-test result is recorded. `PROGRESS.md` states that acquisition is not a build pass.
