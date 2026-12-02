# Test design techniques and where they are applied

## 1. Equivalence partitioning (tests/equivalence_partitioning, TC-EP-)
| Input | Valid classes | Invalid classes |
|---|---|---|
| Search term | matching word, upper case, partial word | no match, number, non-Latin |
| Address mobile | integer in range | too short, too long, non-numeric, decimal |
| ZIP | alphanumeric ≤ 8 | > 8 characters |
| Street | punctuation allowed, ≤ 160 | > 160 |
| Basket quantity | 1 within stock | above stock, text |
| E-mail | simple, plus-tag, dotted subdomain | no `@`, no local part, no domain, space |
One representative per class is tested.

## 2. Boundary value analysis (tests/boundary, TC-BVA-)
Each rule below comes from the source; values are min−1, min, min+1, max−1, max, max+1.
| Field | Rule | Source |
|---|---|---|
| mobileNum | 1,000,000 – 9,999,999,999 | `models/address.ts` |
| zipCode length | 1 – 8 | `models/address.ts` |
| streetAddress length | 1 – 160 | `models/address.ts` |
| card number | 1e15 – 9,999,999,999,999,998 | `models/card.ts` |
| expiry month / year | 1–12 / 2080–2099 | `models/card.ts` |
| basket quantity | ≤ stock and ≤ per-user limit | `routes/basketItems.ts` |
| feedback comment | ≤ 160 (UI) | contact form |
| rating | 1–5 (UI) | contact form slider |
| password | 5–40 (UI) | registration form |
| search term | cut at 200 characters | `routes/search.ts` |

## 3. Decision tables (tests/decision_table, TC-DT-; UI table TC-PW-016; unit table TC-UNIT-036)
**DT1 Login**
| Rule | R1 | R2 | R3 | R4 |
|---|---|---|---|---|
| Known e-mail | Y | Y | N | N |
| Correct password | Y | N | Y | N |
| Result | 200 token | 401 | 401 | 401 |

**DT2 Add to basket** (server order from the source: authentication, then limit/stock check, then basket ownership; R2 uses a valid quantity so that only ownership decides)
| Rule | R1 | R2 | R3 | R4 | R5 |
|---|---|---|---|---|---|
| Authenticated | N | Y | Y | Y | Y |
| Own basket | – | N | Y | Y | Y |
| Within per-user limit | – | – | N | Y | Y |
| In stock | – | – | – | N | Y |
| Result | 401 | 401 | 400 | 400 | 200 |

**DT3 Password change**: current correct × new present × repeat equal → success only when all true; else 401 and old password still works.
**DT4 Feedback**: CAPTCHA correct × rating present → 201 / 400 / 401 / 401.
**DT5 Login button (UI)**: e-mail filled × password filled → enabled only if both.

## 4. State transition (tests/state_transition, TC-ST-)
```
Authentication:  Anonymous --login ok--> Authenticated --token dropped--> Anonymous
                 Anonymous --login fail--> Anonymous
Password:        Old valid --change--> New valid (old rejected)
Basket:          Empty --add--> HasItem --update--> HasItem --delete--> Empty
                 HasItem --checkout--> Empty (reusable)
Invalid:         Removed --update--> error;  Empty --checkout--> should be refused
Review:          NotLiked --like--> Liked --like again--> refused (403)
```
Covered: valid transitions (ST-001, 002, 003, 005, 007) and invalid ones (ST-004, ST-006).

## 5. Path testing (tests/unit/juice_shop/basket-quantity.paths.sqa.test.ts TC-PATH-001..014; tests/path_testing TC-PATH-015..019)
Control-flow of `quantityCheck` (routes/basketItems.ts):
```
 P1 product == null            -> throw
 limit?  no limit ─────────────┐
         limit >= quantity ────┤
         deluxe user ──────────┤ -> stock >= quantity ? next() : 400 out of stock
         otherwise             -> 400 limit message
```
Independent paths: product missing; dependency error; no limit + stock; no limit + no stock; limit ok + stock; limit ok + no stock; limit
exceeded; limit exceeded but deluxe (+ stock / no stock); limit 0 treated as no limit; boundary values. Cyclomatic complexity of the
function is small (about 6), so a basis set is practical. **Coverage claim:** c8 reports statement/branch coverage of the files
measured; this project does **not** claim 100 % path coverage of the application. The login handler is covered at API level
(paths P1–P4 in TC-PATH-015..019).

## 6. Error guessing (tests/invalid_data, TC-INV-)
Based on experience of typical failures: nulls, empty strings, spaces, arrays/objects in place of strings, numbers as text,
wrong content type, oversized bodies, impossible identifiers, odd query strings, Unicode, duplicate e-mail differing in case.

## 7. Exploratory testing
Time-boxed charters in `ExploratoryCharters.md`; notes recorded by the tester (no results are pre-filled).
