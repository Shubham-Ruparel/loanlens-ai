# LoanLens AI

LoanLens compares loan offers after upfront deductions, simulates debt repayment and shows how a monthly budget changes the amount available for debt. The calculators and sample statement work locally. Gemini is optional.

## Run locally

Use Python 3.12. From the folder containing app.py, run these commands in a terminal.

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Select **Explore as guest**. Use fictional information for the demo. To run the tests, use `python -m unittest -v`.

## Optional Gemini setup

Copy `.env.example` to `.env`, add your own key, and restart Streamlit. For a hosted app, use the host's private secrets settings. Keep these names at the top level.

```toml
GEMINI_API_KEY = "your-key-here"
GEMINI_MODEL = "gemini-3.5-flash-lite"
```

Never commit credentials. If your account cannot use the configured model, select an available model supporting PDF input and structured output. To deploy, use the repository root, select app.py as the entry point and use Python 3.12. Include .streamlit/config.toml.

## Two-minute demonstration

1. **Compare loans.** Choose **Try two sample offers**. Both examples borrow ₹1,00,000 for 12 months. Scroll to Saved offers. Ask which costs less if the advertised rates are 12% and 10.5%.
2. **Explain the difference.** Offer B reduces instalments by ₹840.23 in total but adds ₹3,540 in upfront charges. Total outflow increases by ₹2,699.77. Show the effective annual rate and the monthly repayment CSV.
3. **Read a statement.** Expand the PDF importer. Download its sample, upload it and select Extract terms. Verify the amounts, documents and prepayment clause. The imported sample uses the same numbers as Offer B. Adding it creates another entry.
4. **Debt payoff.** Review the editable sample debts. Avalanche prioritises the highest rate. Snowball uses the smallest starting balance first. The chart shows the remaining balance each month.
5. **My budget.** With sample figures, ₹45,000 take-home less ₹27,000 expenses and ₹6,500 minimums leaves ₹11,500. Reserving ₹2,250 leaves ₹9,250 for extra repayment. Return to Debt payoff and select **Use my budget** to apply ₹15,750 including minimums.
6. **AI advisor.** Select a suggested question and download the report. Local mode produces English answers from templates. With a key, opt in to Gemini for open-ended English, Hindi or Gujarati questions.

| Example | EMI | Net received | Fees and GST | Total outflow | EAR |
|---|---:|---:|---:|---:|---:|
| A | ₹8,884.88 | ₹97,640 | ₹2,360 | ₹1,08,978.55 | 17.88% |
| B | ₹8,814.86 | ₹94,100 | ₹5,900 | ₹1,11,678.32 | 24.57% |

## How the project works

| File | Responsibility |
|---|---|
| app.py | Streamlit layout, state, input validation, comparisons, budget controls and exports |
| logic.py | EMI, implied monthly rate, amortisation, payoff simulation and affordability |
| documents.py | Generates a fictional PDF and parses its labelled fields locally |
| models.py | Validates extracted terms with Pydantic |
| agent.py | Optional Gemini requests and deterministic local answers |
| auth.py | Local accounts backed by SQLite with salted scrypt hashes |
| test_project.py | Calculation, document, login and guest workflow tests |
| .streamlit/config.toml | Colour palette, borders and toolbar |

The monthly payment uses a reducing balance. To estimate borrowing cost, the calculator finds the monthly rate that discounts the EMI stream to the cash actually received. It solves this equation by bisection. Simple APR multiplies that rate by 12. EAR compounds it over 12 months. Total outflow is the sum of unrounded instalments plus fees and GST, displayed to paise. Use comparable amounts and terms when ranking offers. These are illustrative estimates, not a lender's regulatory disclosures.

## Scope and privacy

- Loan terms assume fixed rates, end-of-month payments and upfront deductions. The schedule excludes late fees and optional early repayment charges. Rounding individual rows can produce small differences.
- Debt projections use monthly interest, fixed minimums, the initial priority order and a 600-month limit. Card and BNPL figures are simplified illustrations. The budget uses a configurable reserve while savings are below three months of essentials.
- Use only fictional statements. The local parser supports the bundled labelled template, up to six pages and 5 MB. Other layouts require manual entry or optional Gemini extraction. Check every field before saving.
- Enabling remote extraction sends the sample PDF to Gemini. Remote summaries send extracted fields. Remote chat sends the question, recent conversation and the financial and profile context described in the interface.
- Guest data and financial inputs are session-based. SQLite stores usernames, salts and password hashes on the server. Hosted local storage may reset. This is a demonstration app without identity verification, credit bureau access, lender matching or loan approval.
