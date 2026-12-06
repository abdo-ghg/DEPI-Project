# Duplicate & Version Comparison Report

> **Audit Date:** 2026-11-28  
> **Method:** SHA-256 cryptographic hash comparison + content inspection  
> **Tools:** PowerShell `System.Security.Cryptography.SHA256` on raw file bytes

---

## Summary

Three distinct sets of duplicate files were identified across the workspace. All duplicates were confirmed **byte-for-byte identical** using SHA-256 hashing — not just similar in name or size.

| Duplicate Set | Canonical Copy | Duplicate Location(s) | Action |
|---|---|---|---|
| **PRD (PDF)** | `FINTICH\` root | `FINTICH\FINTECH\` | Root copy → canonical; FINTECH copy left in place (not deleted, as original locations untouched) |
| **Project Plan (DOCX)** | `FINTICH\` root | `FINTICH\FINTECH\` | Root copy → canonical; FINTECH copy left in place |
| **FinPilot Tech Description (DOCX)** | `FINTICH\` root | `FINTICH\FINTECH\` | Root copy → canonical; FINTECH copy left in place |
| **8 test data files** | `FINTICH\FINTECH\` | `FINTICH\FinTech_AI_Test_Data_Pack\FinTech_AI_Test_Data_Pack\` | FINTECH copies → canonical; ZIP-extracted folder left as-is; original ZIP preserved in archive |

---

## Hash Evidence

### Group 1: Large Documents (root vs FINTECH folder)

| Filename | Root SHA-256 | FINTECH SHA-256 | Verdict |
|---|---|---|---|
| `FinPilot_Technical_Description_AR_edited.docx` | `505F78DA282627EA0B46E1E601B0FE4F69F4A51C58FE049F8B53CB922BDAEE70` | `505F78DA282627EA0B46E1E601B0FE4F69F4A51C58FE049F8B53CB922BDAEE70` | ✅ **Exact duplicate** |
| `FinTech_CX_Market_Intelligence_Project_Plan_AR.docx` | `A8CF7A50B2EB52ABC6DBC0EDD9B6A8A7C9794FCF28EC1CD329FCF6E453EC9DDD` | `A8CF7A50B2EB52ABC6DBC0EDD9B6A8A7C9794FCF28EC1CD329FCF6E453EC9DDD` | ✅ **Exact duplicate** |
| `FinTech CX & Market Intelligence SaaS - ... PRD.pdf` | `0489727CE4E005F1BDBE96065369DE3CFB5C33B67099A26C9E7F927E6C760A8E` | `0489727CE4E005F1BDBE96065369DE3CFB5C33B67099A26C9E7F927E6C760A8E` | ✅ **Exact duplicate** |

### Group 2: Test Data Files (FINTECH folder vs ZIP-extracted folder)

| Filename | FINTECH SHA-256 | ZIP Extract SHA-256 | Verdict |
|---|---|---|---|
| `00_README_AR.md` | `94791E3E43C604BEE7562DFE905B0EC31732557D26FCB2183BE96F592A399946` | `94791E3E43C604BEE7562DFE905B0EC31732557D26FCB2183BE96F592A399946` | ✅ **Exact duplicate** |
| `01_sample_company_policy.md` | `6113660BC35ECA9E4F8AFCEF6F828D01475D019E0EADC15215F334BC37B7F5FF` | `6113660BC35ECA9E4F8AFCEF6F828D01475D019E0EADC15215F334BC37B7F5FF` | ✅ **Exact duplicate** |
| `02_support_tickets_test.csv` | `610CEF98EC784A26291B6462A92D2D3E1B773B3458810E06C886A3B1897A1F75` | `610CEF98EC784A26291B6462A92D2D3E1B773B3458810E06C886A3B1897A1F75` | ✅ **Exact duplicate** |
| `02_support_tickets_test.json` | `D4B53F1A7E59966C932E22FB248A6564C1D86C9AF4EF223EC091C63F6B2CF7C7` | `D4B53F1A7E59966C932E22FB248A6564C1D86C9AF4EF223EC091C63F6B2CF7C7` | ✅ **Exact duplicate** |
| `03_mock_transactions.csv` | `34E0B051F1294BD8408E1EE67FBD72A017769CD39665DEB6EF6F1435062D9B58` | `34E0B051F1294BD8408E1EE67FBD72A017769CD39665DEB6EF6F1435062D9B58` | ✅ **Exact duplicate** |
| `04_calculator_test_cases.csv` | `318EFCC1A6F9600F62633D9FA23610C9CEBAD4F68CB5A79429FBB235B0E9FD41` | `318EFCC1A6F9600F62633D9FA23610C9CEBAD4F68CB5A79429FBB235B0E9FD41` | ✅ **Exact duplicate** |
| `05_demo_market_data.csv` | `D112D45B764321FB53981C9C16EF6F5D47AC328216E3FE45EE22DAC8CB999B80` | `D112D45B764321FB53981C9C16EF6F5D47AC328216E3FE45EE22DAC8CB999B80` | ✅ **Exact duplicate** |
| `06_model_evaluation_tests.json` | `F768ED0B15096E21A5C59520DA2E35A9760993DA7DDD5570B044D7B78AEB4DF5` | `F768ED0B15096E21A5C59520DA2E35A9760993DA7DDD5570B044D7B78AEB4DF5` | ✅ **Exact duplicate** |

---

## Version Analysis: DOCX vs MD (Company Policy)

The company policy exists in two formats:
- `01_sample_company_policy.docx` — DOCX format, 37.17 KB
- `01_sample_company_policy.md` — Markdown format, 3.39 KB

**Finding:** These are **not duplicates** — they are different format representations of the same document content. The DOCX likely contains formatting, headers, and Word metadata. The MD is a plain-text version of the same policy.

**Decision:** Both are retained in `03_KNOWLEDGE_BASE_AND_RAG/`.
- DOCX → for direct upload to RAG system (better for chunking tools that handle DOCX)
- MD → for human review, version control, and text comparison

---

## Files That Were NOT Deleted

Per safety rules, **no original files were permanently deleted**. The original directory structure (`FINTICH/`, `FINTICH/FINTECH/`, `FINTICH/FinTech_AI_Test_Data_Pack/`) remains intact. The centralized structure in `FINTECH_CX_MARKET_INTELLIGENCE/` holds **copies** of the authoritative files.

This means no information has been lost and all originals can be verified against the canonical copies at any time.

---

## Recommended Cleanup (Requiring Explicit User Approval)

After user review and confirmation, the following cleanup is recommended:

1. **Delete** `FINTICH/FINTECH/FinPilot_Technical_Description_AR_edited.docx` — exact duplicate of root copy (now in `06_REFERENCE_DOCUMENTS/`)
2. **Delete** `FINTICH/FINTECH/FinTech_CX_Market_Intelligence_Project_Plan_AR.docx` — exact duplicate of root copy (now in `05_PROJECT_PLAN_AND_TEAM/`)
3. **Delete** `FINTICH/FINTECH/FinTech CX & Market Intelligence SaaS - ... PRD.pdf` — exact duplicate of root copy (now in `01_PRODUCT_REQUIREMENTS/`)
4. **Delete** `FINTICH/FinTech_AI_Test_Data_Pack/` folder — extracted ZIP contents, all identical to canonical files in `04_TEST_DATA/`
5. **Archive or delete** `FINTICH/FINTECH/` after removing its files — now superseded by `FINTECH_CX_MARKET_INTELLIGENCE/`

> ⚠️ **None of the above has been executed.** Awaiting explicit user approval.

---

*Report completed: 2026-11-28*
