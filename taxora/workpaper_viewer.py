"""Native review-only inspector for the shipped synthetic workpaper examples.

The fixed manifest binds each example's exact bytes. This screen is deliberately
not a client-data import surface. It does not mutate Taxora client storage,
approve source facts, modify elections, calculate a final return, or file.
"""
from __future__ import annotations
from taxora.diagnostics import DiagnosticError
from dataclasses import dataclass
from pathlib import Path
import hashlib,json,re,queue,threading
import tkinter as tk
from tkinter import ttk, filedialog, simpledialog

from .individual_workpapers import run
from .individual_payroll import WorkpaperError

# Populated from verified synthetic fixture bytes at development time.
EXAMPLES = {'retiree': {'label': 'Retirement income and senior deduction', 'file': '1040-retirement-income-2025-synthetic.json', 'sha256': 'a24dfc6adb7148137704ad1fb6babcb0c6a3875e19afd210895e4d40b2a7ebbf'}, 'sales': {'label': 'Texas sales tax and Schedule A', 'file': '1040-schedule-a-sales-2025-synthetic.json', 'sha256': '0a2f1f1cf12bb8046b5a36c0f2f1fa7fbb0962a3e005da0ecb9739138db5ab26'}, 'employment': {'label': 'Wages and self-employment tax', 'file': '1040-employment-tax-2025-synthetic.json', 'sha256': '03743e84a619ce2bda7ca333f5d4eee5e695732e2cd1d4ef6e81403e3bcf3d40'}, 'settlement': {'label': 'Refund, penalty and next-year credit', 'file': '1040-settlement-2025-synthetic.json', 'sha256': 'c1667680e887d9c931a344b9ab2d39975fbdb06b395e28de5614e34a055b4886'}, 'tax-refund': {'label': 'Retirement through federal tax and refund', 'file': '1040-tax-refund-2025-synthetic.json', 'sha256': '9b0169e2d21ffe300680ec072a9cf349e0ba69551e199dafcd6873edb3266964'}, 'qbi-tax': {'label': 'QBI and preferential investment-income tax', 'file': '1040-qbi-tax-2025-synthetic.json', 'sha256': 'a952c1b11e94194550cd68d095a955f8b0f63a93c45f07291f41bf2b32711e40'}, 'child-refund': {'label': 'Child tax credits and refund', 'file': '1040-child-credits-refund-2025-synthetic.json', 'sha256': 'b82a25bba09cd6e739cb88818bcb83a7551e3290f87c875f7aaef56005bd1195'}}
EXAMPLES['corporate-reconciliation'] = {'label': 'Corporate balance sheets and book-to-tax reconciliation', 'file': '1120-reconciliation-2025-synthetic.json', 'sha256': '0563fffee7afaeae5e892c548fb0af6b1df2749ce3f3f382e0a888d96d032a24', 'schema': 'taxora/reviewed-corporate-reconciliation/1', 'review_digest': '414433e5beb69a0a6df5c0f3393523d0a928e0e56f0ff55c672a3bac5e3953cf'}
EXAMPLES['corporate-return-chain'] = {'label': 'Corporate income, book reconciliation and refund', 'file': '1120-ordinary-return-chain-2025-synthetic.json', 'sha256': '83d9782e710fe56293c32367609126a3061559008ecc0b16df8d156c38976241', 'schema': 'taxora/reviewed-corporate-return-chain/1', 'review_digest': '59ae7cb6b87764fe19ccf79bd3705201fe7eceb1115791564d6f0a57cde6dd3d'}
EXAMPLES['scorp-allocation'] = {'label': 'S corporation shareholder allocations', 'file': '1120-s-allocations-2025-synthetic.json', 'sha256': '7f891a2979da8a5bd5b04b3dab2c1d3b093eb86775450202ea8b388473305de9', 'schema': 'taxora/reviewed-scorp-allocation/1', 'review_digest': 'e6a3c27b83cd9d129367ca4f20dd78ea849ecd3df97c5f96e21aef157badfceb'}
EXAMPLES['shareholder-basis'] = {'label': 'Shareholder stock and debt basis', 'file': '7203-basis-2025-synthetic.json', 'sha256': '332a1a70254232a7134463296016d7b9b11481445067a177bdffd90f25e78825', 'schema': 'taxora/reviewed-shareholder-basis/1', 'review_digest': '6238a3284d8c020bbbb4b230d3ac71c2326bcec49d0d8990fee7c96c42ead2f9'}
EXAMPLES['partnership-allocation'] = {'label': 'Partnership income, K-1 and liabilities', 'file': '1065-allocation-2025-synthetic.json', 'sha256': 'c48f5fd693424d706a4d6bd8879a81017fa09b606cd036643be2b814d0367f70', 'schema': 'taxora/reviewed-partnership-allocation/1', 'review_digest': '6a68d3f9618630fce5d65a44a5ee191687e06b890de066a4a157ec2a0575f93d'}
EXAMPLES['partnership-basis'] = {'label': 'Partner outside basis and suspended losses', 'file': '1065-partner-basis-2025-synthetic.json', 'sha256': '165d50553689c26172a1285540e3c4d3ac6a1432da5e217d97be3c25e00531ae', 'schema': 'taxora/reviewed-partnership-basis/1', 'review_digest': '75d86c8c6488473251fffe89bc561590c993bd32f82450aff217e3ba09be5115'}
EXAMPLES['loss-limitations'] = {'label': 'Basis, at-risk and passive loss limitations', 'file': '6198-8582-loss-limitations-2025-synthetic.json', 'schema': 'taxora/reviewed-ordinary-loss-limitations/1', 'sha256': 'fc062e18cc6f0da780a47c5310267576836071a8210c7df127df38f6fc80ee0f', 'review_digest': '69393fcfbf18d7ca242617e670b7713a0d644151f73ce35af118b2b3546a5d48'}
EXAMPLES['excess-business-loss'] = {'label': 'Excess business loss limitation', 'file': '461-excess-business-loss-2025-synthetic.json', 'schema': 'taxora/reviewed-excess-business-loss/1', 'sha256': '24bd7d0dc4dfa58a8799800308db2b1cdb610f609328b8d20000faadd68205b5', 'review_digest': '5579adddd3c6771e4961512987eeb33b133f7a93b564d3973ab29ed7b887d38e'}
EXAMPLES['individual-nol'] = {'label': 'Individual net operating loss continuity', 'file': '172-individual-nol-2025-synthetic.json', 'schema': 'taxora/reviewed-individual-nol/1', 'sha256': '3e2cb59342ba4602d3151a21fa4b30c1adac7d672d2876cf58562f0aba3e7c4c', 'review_digest': 'c64254d82d62fc9c98779ca03c248f669677a30b15ff98b12030df5056b46bb1'}
EXAMPLES['linked-k1'] = {'label': 'Linked partnership and S corporation K-1 sources', 'file': 'linked-k1-2025-synthetic.json', 'schema': 'taxora/reviewed-linked-k1/1', 'sha256': '8f36c90b0c7fc0821951e17e74c6fbfbfbb364c2d0bd92eba9ccadfaa021b964', 'review_digest': '5fd3823a244646875b92ceaaaaf64afb823ffd67605c791ec3c2e433b9be91c4'}
EXAMPLES['linked-k1-basis-stock'] = {'label': 'Linked S corporation K-1 and shareholder basis', 'file': 'linked-k1-basis-stock-2025-synthetic.json', 'schema': 'taxora/reviewed-linked-k1-basis/1', 'sha256': '5251aeb51e0def7d0e2c62bb0a433e9fa77ce45d49477f92cd7b19b2d95a4d83', 'review_digest': '6ac83f335a7e3309156bd20c4bad2f0ac3ef37e8dd9abd5ca1e236386950fc8a'}
EXAMPLES['linked-k1-basis-partner'] = {'label': 'Linked partnership K-1 and outside basis', 'file': 'linked-k1-basis-partner-2025-synthetic.json', 'schema': 'taxora/reviewed-linked-k1-basis/1', 'sha256': 'e8aed43c5e15b38d7f3269b3a3021163ffaa9ef85d1610def6303b5b3c7ab3ce', 'review_digest': 'a88c8bd28c54308fe0ba2db2ab8bd56a74baba89b8d9f9f2fb2ac701baa724fd'}
EXAMPLES['linked-k1-loss-stock'] = {'label': 'Linked S corporation basis, at-risk and passive loss', 'file': 'linked-k1-loss-stock-2025-synthetic.json', 'schema': 'taxora/reviewed-linked-k1-loss/1', 'sha256': '5179dc95032813b025b2bee9fab73d95105714c1b5548d66be6648369733c37f', 'review_digest': '491fe2a7b5db4ae03b85dca7dc70cf083ea2960df56e02f9566dc4942c2b4e77'}
EXAMPLES['linked-k1-loss-partner'] = {'label': 'Linked partnership basis and rental loss limitations', 'file': 'linked-k1-loss-partner-2025-synthetic.json', 'schema': 'taxora/reviewed-linked-k1-loss/1', 'sha256': 'e3e1b30364785988d3cff6ae66217a994489062b38d9ae4915874c124410eca8', 'review_digest': '817f185b2c1ef68f83666bed9257f848ce03e48d238e5253d2d2de710b562704'}
EXAMPLES['linked-k1-nol-chain'] = {'label': 'Linked K-1 through ordinary loss and NOL continuity', 'file': 'linked-k1-nol-chain-2025-synthetic.json', 'schema': 'taxora/reviewed-linked-k1-nol-chain/1', 'sha256': '598fefa617e412e1e1c2c8838ada535e6b6caf9f6c98a1d0e58288b824c04e4d', 'review_digest': '95868ac92b145b698646e0fec7dfdda6b6214d94ed9ba946ebd3cfa3963e8c9c'}
EXAMPLES['linked-k1-income-portfolio'] = {'label': 'Linked K-1 portfolio and individual AGI', 'file': 'linked-k1-income-portfolio-2025-synthetic.json', 'schema': 'taxora/reviewed-linked-k1-income/1', 'sha256': 'e98baa7f7d813c3f60ab69500cd52661d98c2762bba06862021f06712c723e76', 'review_digest': 'df21827a76b171cc93a2b533f0c306ab6804fbc1643f612ae90b45f17f0f8576'}
EXAMPLES['linked-k1-income-ordinary'] = {'label': 'Linked ordinary K-1 loss, NOL and individual AGI', 'file': 'linked-k1-income-ordinary-2025-synthetic.json', 'schema': 'taxora/reviewed-linked-k1-income/1', 'sha256': '416d333a449afa50557182aa3b4a456fc3f23c64289c08d6d07cbf9eeef54439', 'review_digest': '69c78dfb9b35e6d19eaaaec832b6c90c1d9a27a3be44328ce48c4257a8c5684e'}
EXAMPLES['linked-k1-tax-portfolio'] = {'label': 'Linked K-1 income through tax and settlement', 'file': 'linked-k1-tax-portfolio-2025-synthetic.json', 'schema': 'taxora/reviewed-linked-k1-tax/1', 'sha256': '4bf4fb1fdd8ebfc43d91b104384f3f5c4afdb7a0843d3b27521695ba7783be65', 'review_digest': '601ca5d4a8b0d76c61d4bced9ea70caf6b903db0cf6bf832b489c3edc2180b51'}
EXAMPLES['linked-k1-tax-child'] = {'label': 'Linked K-1 income, child credits and settlement', 'file': 'linked-k1-tax-child-2025-synthetic.json', 'schema': 'taxora/reviewed-linked-k1-tax/1', 'sha256': '858bd053880026e0272d73929e6fba325f43c5c9565bb85c8165ce09b721dd26', 'review_digest': '1987940cec11488e81b733f333cb65e662322bae9ca91abdb83aa98779dac1dd'}
EXAMPLES['linked-k1-tax-nol'] = {'label': 'Linked K-1 ordinary loss, NOL, tax and settlement', 'file': 'linked-k1-tax-nol-2025-synthetic.json', 'schema': 'taxora/reviewed-linked-k1-tax/1', 'sha256': 'f0910f4f085088ae85e8f5576b1499a5f3abe1de348611fdd205d83efea91837', 'review_digest': 'e2e08296644362f1e1157c6b1ad65c1753324bd92851a35faf3ccb63d716850d'}
LIMIT_BYTES=1024*1024
LABELS={
 "1040":{"1z":"Total wages","2a":"Tax-exempt interest","2b":"Taxable interest","3a":"Qualified dividends (subset)",
         "3b":"Ordinary dividends","4a":"Gross IRA distributions","4b":"Taxable IRA distributions",
         "5a":"Gross pensions and annuities","5b":"Taxable pensions and annuities",
         "6a":"Net Social Security benefits","6b":"Taxable Social Security benefits","7a":"Capital gain or loss",
         "8":"Additional income","9":"Total income","10":"Adjustments to income","11a":"Adjusted gross income",
         "11b":"Adjusted gross income","12e":"Standard or itemized deduction","13a":"Qualified business income deduction","13b":"Schedule 1-A deduction","14":"Total deductions",
         "15":"Taxable income","16":"Regular federal income tax",
         "23":"Other taxes","24":"Total tax","25d":"Federal income tax withholding","26":"Estimated tax and prior overpayment",
         "31":"Schedule 3 payments and refundable credits","32":"Other payments and refundable credits",
         "33":"Total payments","34":"Overpayment","35a":"Refund","36":"Apply to next year","37":"Amount owed","38":"Estimated tax penalty"},
 "SE":{"3":"Net self-employment profit","4a":"Adjusted self-employment earnings","6":"Net earnings subject to tax",
       "7":"Social Security wage base","8a":"Social Security wages and tips","9":"Remaining wage base",
       "10":"Social Security tax","11":"Medicare tax","12":"Self-employment tax","13":"Deductible half of SE tax"},
 "8959":{"4":"Medicare wages","5":"Filing-status threshold","7":"Additional tax on wages",
         "8":"Self-employment earnings","13":"Additional tax on self-employment","18":"Additional Medicare Tax",
         "19":"Medicare withholding","21":"Regular Medicare withholding","24":"Additional Medicare withholding"},
 "8606":{"1":"Nondeductible contributions","2":"Prior basis","3":"Total basis","4":"Contributions made after year-end",
         "5":"Basis available for distributions","6":"Year-end IRA value","7":"Ordinary distributions",
         "8":"Roth conversions","9":"Pro-rata denominator","10":"Nontaxable proportion","11":"Nontaxable conversions",
         "12":"Nontaxable distributions","13":"Basis recovered","14":"Remaining basis","15c":"Taxable ordinary distributions",
         "16":"Gross conversions","17":"Conversion basis recovered","18":"Taxable conversions"},
 "SS":{"1":"Net benefits","2":"Half of benefits","3":"Other taxable income","4":"Tax-exempt interest",
       "5":"Combined income before adjustments","6":"Worksheet adjustments","7":"Provisional income","8":"Base amount",
       "10":"Threshold band","16":"Calculated taxable benefits","17":"85 percent cap","18":"Taxable benefits"},
 "A":{"1":"Net medical expenses","3":"Medical AGI floor","4":"Deductible medical expenses","5a":"State income or sales tax",
      "5b":"Real estate tax","5c":"Personal property tax","5d":"Total state and local taxes","5e":"Allowed SALT deduction",
      "8e":"Mortgage interest and points","9":"Investment interest","10":"Total interest","11":"Current cash gifts",
      "13":"Charitable carryover deduction","14":"Total charity deduction","17":"Itemized deductions"},
 "SALES":{"1":"State allowance","2":"Local table allowance","3":"Local tax rate (%)","4":"State rate (%)",
          "5":"Local-to-state rate ratio","6":"Local allowance","7":"Qualifying specified-item taxes","8":"Total sales-tax allowance"},
 "PENSION":{"1":"Gross payments","2":"Original contract cost","3":"Expected monthly payments","4":"Monthly tax-free amount",
            "5":"Annual exclusion before remaining-basis limit","6":"Prior cost recovered","7":"Remaining cost",
            "8":"Current cost recovery","9":"Taxable pension","10":"Recovered through this year","11":"Remaining cost"},
 "1A":{"13":"Qualified tips deduction","21":"Qualified overtime deduction","30":"Vehicle interest deduction",
       "37":"Enhanced senior deduction","38":"Total additional deductions"},
 "8812":{"3":"Modified adjusted gross income","4":"Qualifying child count","5":"Child tax credit before limits",
         "6":"Other dependent count","7":"Other dependent credit","10":"Rounded phaseout base",
         "11":"Phaseout reduction","12":"Credit after phaseout","13":"Tax liability limitation",
         "14":"Nonrefundable credit","16b":"Refundable per-child cap","18a":"Earned income",
         "20":"Earned income formula","25":"Alternative payroll formula","27":"Additional child tax credit"},
 "8995":{"2":"Net qualified business income","3":"Prior business loss","4":"Positive business income",
         "5":"20 percent business component","6":"REIT and PTP income or loss","7":"Prior REIT/PTP loss",
         "8":"Positive REIT/PTP income","9":"20 percent REIT/PTP component","10":"Deduction before income limit",
         "11":"Taxable income before QBI","12":"Net capital gain and qualified dividends",
         "13":"Income after preferential gains","14":"20 percent income limit","15":"Allowed QBI deduction",
         "16":"Business loss carryforward","17":"REIT/PTP loss carryforward"},
 "QDCGT":{"1":"Taxable income","2":"Qualified dividends","3":"Eligible net capital gain",
          "5":"Ordinary taxable income","9":"Gains taxed at 0 percent","17":"Gains taxed at 15 percent",
          "18":"Tax at 15 percent","20":"Gains taxed at 20 percent","21":"Tax at 20 percent",
          "22":"Ordinary component tax","23":"Preferential combined tax","24":"All-ordinary tax",
          "25":"Allowed regular income tax"},
 "RETURN":{"schedule1.15":"Deductible part of self-employment tax","schedule2.4":"Self-employment tax",
           "schedule2.11":"Additional Medicare Tax","schedule3.11":"Excess Social Security credit",
           "1040.25c.additional_medicare_component":"Additional Medicare withholding component",
           "1040.25b.retirement_component":"Retirement withholding component",
           "1040.12e":"Selected standard or itemized deduction","1040.13b":"Schedule 1-A deduction"}}
LABELS.update({'1120-L': {'1': 'Cash', '2a': 'Trade receivables', '2b': 'Allowance for bad debts', '3': 'Inventories', '4': 'U.S. government obligations', '5': 'Tax-exempt securities', '6': 'Other current assets', '7': 'Loans to shareholders', '8': 'Mortgage and real estate loans', '9': 'Other investments', '10a': 'Depreciable assets', '10b': 'Accumulated depreciation', '11a': 'Depletable assets', '11b': 'Accumulated depletion', '12': 'Land', '13a': 'Amortizable intangibles', '13b': 'Accumulated amortization', '14': 'Other assets', '15': 'Total assets', '16': 'Accounts payable', '17': 'Short-term debt', '18': 'Other current liabilities', '19': 'Loans from shareholders', '20': 'Long-term debt', '21': 'Other liabilities', '22a': 'Preferred stock', '22b': 'Common stock', '22': 'Total capital stock', '23': 'Additional paid-in capital', '24': 'Appropriated retained earnings', '25': 'Unappropriated retained earnings', '26': 'Equity adjustments', '27': 'Treasury stock', '28': "Total liabilities and shareholders' equity", 'net_2': 'Net receivables', 'net_10': 'Net depreciable assets', 'net_11': 'Net depletable assets', 'net_13': 'Net intangibles'}, '1120-M1': {'1': 'Net income per books', '2': 'Federal income tax per books', '3': 'Excess capital losses', '4': 'Taxable income not recorded on books', '5a': 'Book depreciation', '5b': 'Book charitable contributions', '5c': 'Travel and entertainment', '5other': 'Other book expenses not deducted', '5': 'Total expenses not deducted', '6': 'Subtotal income plus additions', '7interest': 'Tax-exempt interest', '7other': 'Other book income excluded', '7': 'Total book income excluded', '8a': 'Tax depreciation', '8b': 'Tax charitable deductions', '8other': 'Other deductions not charged to books', '8': 'Total deductions not charged to books', '9': 'Total exclusions and deductions', '10': 'Taxable income before NOL and special deductions'}, '1120-M2': {'1': 'Beginning unappropriated retained earnings', '2': 'Net income (loss) per books', '3': 'Other increases', '4': 'Beginning balance plus income and increases', '5a': 'Cash distributions', '5b': 'Stock distributions', '5c': 'Property distributions', '6': 'Other decreases', '7': 'Total distributions and decreases', '8': 'Ending unappropriated retained earnings'}})
LABELS.update({'1120-P1': {'1a': 'Gross receipts or sales', '1b': 'Returns and allowances', '1c': 'Net sales', '2': 'Cost of goods sold', '3': 'Gross profit', '4': 'Dividends and inclusions', '5': 'Interest', '6': 'Gross rents', '7': 'Gross royalties', '8': 'Net capital gain', '9': 'Net Form 4797 gain or loss', '10': 'Other income', '11': 'Total income', '12': 'Officer compensation', '13': 'Salaries and wages', '14': 'Repairs and maintenance', '15': 'Bad debts', '16': 'Rents', '17': 'Taxes and licenses', '18': 'Allowed interest', '19': 'Allowed charitable contributions', '20': 'Tax depreciation', '21': 'Depletion', '22': 'Advertising', '23': 'Pension and profit-sharing plans', '24': 'Employee benefit programs', '25': 'Energy-efficient commercial buildings', '26': 'Other deductions', '27': 'Total deductions', '28': 'Income before NOL and special deductions', '29a': 'NOL deduction', '29b': 'Special deductions', '29c': 'Total NOL and special deductions', '30': 'Taxable income', '31': 'Total tax', '32': 'Section 1062 first installment', '33': 'Payments and credits', '34': 'Estimated tax penalty', '35': 'Amount owed', '36': 'Overpayment', '37a': 'Credit to 2026 estimated tax', '37b': 'Refund'}, '1120-J': {'1a': 'Regular income tax', '1b': 'Tax from Form 1120-L', '1c': 'Section 1291 tax', '1d': 'Form 8978 tax adjustment', '1e': 'Section 197(f) tax', '1f': 'Base erosion minimum tax', '1g': 'Form 4255 tax', '1z': 'Other chapter 1 tax', '2': 'Total income tax', '3': 'Corporate alternative minimum tax', '4': 'Tax before credits', '5a': 'Foreign tax credit', '5b': 'Form 8834 credit', '5c': 'Allowed general business credit', '5d': 'Prior minimum tax credit', '5e': 'Bond credits', '5f': 'Form 8978 adjustment', '6': 'Total nonrefundable credits', '7': 'Tax after credits', '8': 'Personal holding company tax', '9a': 'Form 4255 recapture', '9b': 'Low-income housing credit recapture', '9c': 'Contract look-back interest', '9d': 'Income forecast look-back interest', '9e': 'Qualifying shipping alternative tax', '9f': 'Section 453A interest or tax', '9g': 'Section 453(l) interest or tax', '9z': 'Other taxes and interest', '10': 'Total other taxes', '11a': 'Tax before deferral', '11b': 'Deferred QEF tax', '11c': 'Deferred LIFO tax', '12': 'Total tax', '13': 'Prior-year overpayment credited', '14': 'Estimated payments', '15': 'Quick refund applied for (subtract)', '17': 'Extension payment', '18': 'Federal withholding', '19': 'Total payments', '20a': 'Form 2439 credit', '20b': 'Allowed fuel credit', '20c': 'Chapter 3 or 4 withholding', '20z': 'Other refundable credits', '21': 'Total refundable credits', '22a': 'Elective payment election', '22b': 'Section 1062 net tax liability', '23': 'Total payments and credits'}})
LABELS["1120S-K"]={"1":"Ordinary business income or loss","2":"Net rental real estate income or loss",
 "3":"Other net rental income or loss","4":"Interest","5a":"Ordinary dividends","5b":"Qualified dividends (subset)",
 "6":"Royalties","7":"Net short-term capital gain or loss","8a":"Net long-term capital gain or loss",
 "9":"Net section 1231 gain or loss","11":"Section 179 deduction","16a":"Tax-exempt interest",
 "16b":"Other tax-exempt income","16c":"Nondeductible expenses","16d":"Actual nondividend distributions",
 "16e":"Actual shareholder loan repayments"}
LABELS["7203-I"]={"1":"Opening stock basis","2":"Capital contributions","3a":"Ordinary business income",
 "3b":"Rental real estate income","3c":"Other rental income","3d":"Interest","3e":"Ordinary dividends",
 "3f":"Royalties","3g":"Net capital gains","3h":"Section 1231 gains","3i":"Other income","3k":"Tax-exempt income",
 "4":"Income increasing basis","5":"Basis before distributions","6":"Nondividend distributions","7":"Basis after distributions",
 "8a":"Nondeductible expenses","9":"Nondeductible reductions","10":"Basis before losses","11":"Losses allowed by stock basis",
 "12":"Debt basis restoration","14":"Total reductions","15":"Ending stock basis"}
LABELS["7203-II"]={"16":"Opening loan principal","17":"New note principal","18":"Principal before repayment",
 "19":"Principal repaid","20":"Closing loan principal","21":"Opening debt basis","22":"New note basis",
 "23":"Restored debt basis","24":"Basis before repayment","26":"Nontaxable repayment","27":"Basis after repayment",
 "28":"Nondeductible expenses reducing debt basis","29":"Debt basis before losses","30":"Losses allowed by debt basis",
 "31":"Ending debt basis","32":"Principal repayment","33":"Nontaxable repayment","34":"Capital gain candidate"}
LABELS["7203-III"]={"35":"Ordinary business loss","36":"Rental real estate loss","37":"Other rental loss",
 "38":"Net capital loss","39":"Section 1231 loss","40":"Other loss","41":"Section 179 deduction",
 "42":"Cash charitable contributions","43":"Investment interest","44":"Section 59(e)(2) expenditures",
 "45":"Other deductions","46":"Foreign tax","47":"Totals"}
LABELS["1065-K"]={"1":"Ordinary business income or loss","2":"Rental real estate income or loss",
 "3":"Other net rental income or loss","4a":"Guaranteed payments for services","4b":"Guaranteed payments for capital",
 "4c":"Total guaranteed payments (subset total)","5":"Interest","6a":"Ordinary dividends","6b":"Qualified dividends (subset)",
 "6c":"Dividend equivalents","7":"Royalties","8":"Short-term capital gain or loss","9a":"Long-term capital gain or loss",
 "10":"Section 1231 gain or loss","12":"Section 179 deduction","13A":"Cash charitable contributions (60%)",
 "13B":"Cash charitable contributions (30%)","13H":"Investment interest","18A":"Tax-exempt interest","18B":"Other tax-exempt income",
 "18C":"Nondeductible expenses","19A":"Cash distributions","19D":"Deemed cash distributions from net debt reductions"}
LABELS["1065-BASIS-I"]={"1":"Opening outside basis","2":"Cash contributions","3a":"Closing liability share",
 "3b":"Opening liability share","3c":"Net liability movement","3e":"Liability increase",
 "4a":"Ordinary business income","4b":"Rental real estate income","4c":"Other rental income","4d":"Interest",
 "4e":"Ordinary dividends","4f":"Dividend equivalents","4g":"Royalties","4h":"Short-term capital gain",
 "4i":"Long-term capital gain","4j":"Section 1231 gain","4l":"Tax-exempt income","4o":"Income increasing basis",
 "7":"Basis before decreases","8a":"Cash distributions (subtract)","8d":"Total distributions (subtract)",
 "9a":"Net liability reduction (subtract)","9c":"Liability reductions (subtract)","10":"Total reductions",
 "11a":"Basis after distributions","11b":"Distribution gain candidate"}
LABELS["1065-BASIS-II"]={"12":"Nondeductible expenses","13":"Oil and gas depletion","15a":"Ordinary business loss",
 "15b":"Rental real estate loss","15c":"Other rental loss","15d":"Foreign taxes","15e":"Short-term capital loss",
 "15f":"Long-term capital loss","15g":"Section 1231 loss","15h":"Other losses","15i":"Section 179",
 "15j":"Charitable contributions","15k":"Investment interest","15l":"Royalty deductions","15m":"Section 59(e)(2)",
 "15n":"EBIE","15o":"Portfolio deductions","15p":"Other deductions","15q":"BIE","15r":"Other basis decreases","15s":"Totals"}
LABELS["1065-BASIS-TOTALS"]={"14":"Basis after nondeductibles","15t":"Total claimed losses and deductions",
 "16":"Basis-allowed losses (subtract)","17":"Unused EBIE at disposition","18":"Ending outside basis"}
LABELS["461"]={"1":"Reserved","2":"Schedule C","3":"Capital gain or loss","4":"Other gains or losses",
 "5":"Supplemental income or loss","6":"Farm income or loss","7":"Reserved","8":"Other business income or deductions",
 "9":"Total income or loss items","10":"Nonbusiness income/gain excluded","11":"Nonbusiness deductions/capital losses excluded",
 "12":"Net nonbusiness amounts","13":"Adjustment","14":"Net qualifying business income or loss","15":"2025 threshold",
 "16":"Income or loss after threshold calculation"}
LABELS["172"]={"1":"AGI less standard or itemized deductions","2":"Nonbusiness capital losses","3":"Nonbusiness capital gains",
 "4":"Excess nonbusiness capital losses","5":"Excess nonbusiness capital gains","6":"Nonbusiness deductions","7":"Other nonbusiness income",
 "8":"Available nonbusiness income","9":"Excess nonbusiness deductions","10":"Nonbusiness capital gain available",
 "11":"Business capital losses","12":"Business capital gains","13":"Capital gains available","14":"Excess business capital losses",
 "15":"Combined excess capital losses","16":"Net Schedule D loss","17":"Section 1202 exclusion","18":"Adjusted net capital loss",
 "19":"Capital loss deduction","20":"Loss beyond deduction","21":"Additional adjustment","22":"Capital loss addback",
 "23":"NOL deduction from other years","24":"Ordinary current-year net operating loss"}
STANDARD_LABELS={"regular":"Regular standard deduction","basic_after_dependent_limit":"Base after dependent limit",
 "additional":"Additional age/blindness deduction","standard_allowed":"Allowed standard deduction",
 "itemized_allowed":"Reviewed itemized deduction","selected_method":"Reviewed election","selected":"Selected deduction"}
class ExampleError(DiagnosticError):
    default_form = 'Workpaper viewer example'
    default_fix = 'Use a shipped synthetic workpaper example with valid JSON numeric types, as named in the message.'
@dataclass(frozen=True)
class Display:
    summary:tuple
    groups:tuple
    diagnostics:tuple
    sources:tuple

def _reject_float(_):raise ExampleError("Invalid JSON numeric type.")
def _object(pairs):
    out={}
    for key,val in pairs:
        if key in out:raise ExampleError("Duplicate JSON key.")
        out[key]=val
    return out

def decode_example(key,raw):
    if key not in EXAMPLES or type(raw) is not bytes or len(raw)>LIMIT_BYTES:
        raise ExampleError("Unknown or oversized synthetic example.")
    expected=EXAMPLES[key]["sha256"]
    if hashlib.sha256(raw).hexdigest()!=expected:
        raise ExampleError("Bundled synthetic example differs from its verified source.")
    try:q=json.loads(raw.decode("utf-8"),object_pairs_hook=_object,parse_float=_reject_float,parse_constant=_reject_float)
    except (ValueError,UnicodeError,RecursionError) as e:raise ExampleError("Invalid synthetic example.") from e
    if type(q) is not dict or q.get("schema")!=EXAMPLES[key].get("schema","taxora/individual-workpaper-request/1") or q.get("tax_year")!=2025:
        raise ExampleError("Unexpected synthetic example schema.")
    return q

def read_example(directory,key):
    if key not in EXAMPLES:raise ExampleError("Unknown synthetic example.")
    base=Path(directory).resolve()
    p=base/EXAMPLES[key]["file"]
    if p.is_symlink() or p.resolve().parent!=base:
        raise ExampleError("Example must be a bundled ordinary file.")
    try:
        with p.open("rb") as f:raw=f.read(LIMIT_BYTES+1)
    except OSError as e:raise ExampleError("Bundled synthetic example is unavailable.") from e
    return decode_example(key,raw)

def display_value(x):
    if x is None:return "-"
    if type(x) is bool:return "Yes" if x else "No"
    if type(x) is str and re.fullmatch(r"-?(?:0|[1-9][0-9]*)\.[0-9]{2}",x):
        neg=x.startswith("-");a,b=x.lstrip("-").split(".")
        return ("-" if neg else "")+"$"+format(int(a),",")+"."+b
    return str(x)

def build_display(result):
    if type(result) is not dict or result.get("tax_year")!=2025 or any(result.get(k) is not False for k in ("can_finalize","can_file","can_efile")):
        raise ExampleError("Only verified nonfilable workpaper results can be displayed.")
    groups=[];summary=[];diagnostics=[];sources=[]
    def add(title,m,kind="RETURN"):
        if not m:return
        labels=STANDARD_LABELS if kind=="STD" else LABELS.get(kind,{})
        rows=tuple((str(k),labels.get(str(k),"Workpaper line "+str(k)),display_value(v)) for k,v in m.items()
                   if v is None or type(v) in (str,int,bool))
        if rows:groups.append((title,rows))
    def metric(name,v):
        if v is not None:summary.append((name,display_value(v)))

    if result.get("schema")=="taxora/linked-k1-tax-workpaper/1":
        metric("Reconciled component",result["component_reconciled"])
        add("Linked tax reviewed stages",result["stage_reconciliation"])
        add("Linked tax review digests",{k:result[k] for k in ("linked_income_digest","individual_tax_digest")})
        add("Linked tax route",{"route":result["route"]})
        add("Linked income-to-tax reconciliation differences",{k:v["difference"] for k,v in result["controls"].items()})
        if result["component_reconciled"]:
            prior=result["linked_income_result"];candidate=result["individual_tax_result"]
            if prior["schedule1_components"] is not None:
                add("Schedule 1 - Linked loss and NOL components",prior["schedule1_components"])
                no=prior["loss_nol_result"]["summary"]
                metric("Total NOL carryout candidate",no["total_carryout_candidate"])
                add("Linked loss and NOL continuity",no)
            add("K-1 portfolio amounts",{k:v["linked_amount"] for k,v in prior["controls"].items() if "linked_amount" in v})
            nested=build_display(candidate)
            summary.extend(nested.summary)
            groups.extend(nested.groups)
    elif result.get("schema")=="taxora/linked-k1-income-workpaper/1":
        metric("Reconciled component",result["component_reconciled"])
        metric("Linked K-1 sources",result["linked_source_count"])
        add("Linked individual income review",{"mode":result["mode"],"linked K-1 digest":result["linked_k1_digest"],
            "individual income digest":result["income_workpaper_digest"],"linked loss/NOL digest":result["loss_nol_chain_digest"]})
        add("Issuer fingerprints",{str(i+1):v for i,v in enumerate(result["source_fingerprints"])})
        add("Portfolio amounts from K-1",{k:v["linked_amount"] for k,v in result["controls"].items() if "linked_amount" in v})
        add("Reviewed nonlinked portfolio amounts",{k:v["nonlinked_amount"] for k,v in result["controls"].items() if "nonlinked_amount" in v})
        add("Individual income reconciliation differences",{k:v["difference"] for k,v in result["controls"].items()})
        if result["component_reconciled"] and result["income_result"] is not None:
            add("Schedule 1 - Linked loss and NOL components",result["schedule1_components"])
            nested=build_display(result["income_result"])
            summary.extend(nested.summary)
            groups.extend(nested.groups)
    elif result.get("schema")=="taxora/linked-k1-nol-chain-workpaper/1":
        metric("Reconciled component",result["component_reconciled"])
        add("Loss chain reviewed stages",result["stage_reconciliation"])
        add("Linked review digests",{k:result[k] for k in ("linked_loss_digest","form461_digest","nol_review_digest")})
        if result["component_reconciled"]:
            s=result["summary"]
            for label,k in (("Basis suspended losses","basis_suspended"),("At-risk suspended losses","at_risk_suspended"),("Passive suspended losses","passive_suspended"),("Net reportable candidate","activity_net_reportable_candidate"),("Excess business loss","excess_business_loss"),("Ordinary new NOL","ordinary_new_nol"),("Total NOL carryout candidate","total_carryout_candidate")):
                metric(label,s[k])
            for k in ("linked_loss_result","form461_result","form172_result"):
                nested=build_display(result[k])
                groups.extend(nested.groups)
    elif result.get("schema")=="taxora/linked-k1-loss-workpaper/1":
        metric("Reconciled component",result["component_reconciled"])
        metric("Recomputed linked basis reviews",len(result["basis_receipts"]))
        add("Linked review digests",{k:result[k] for k in ("linked_k1_digest","loss_review_digest")})
        for receipt in result["basis_receipts"]:
            add("Recipient basis receipt - "+receipt["owner_id"]+" / "+receipt["issuer_id"],receipt)
        for link in result["activity_links"]:
            add("Issuer and basis activity - "+link["activity_id"],link)
        add("Issuer-to-activity reconciliation differences",{k:v["difference"] for k,v in result["controls"].items()})
        add("Independent activity reconciliation differences",{k:v["difference"] for k,v in result["loss_source_controls"].items()})
        if result["component_reconciled"] and result["loss_result"] is not None:
            nested=build_display(result["loss_result"])
            summary.extend((k,v) for k,v in nested.summary if k!="Reconciled component")
            groups.extend(nested.groups)
    if result.get("schema")=="taxora/linked-k1-basis-workpaper/1":
        metric("Reconciled component",result["component_reconciled"])
        add("Linked issuer and recipient revision",{k:result[k] for k in (
            "issuer_form","issuer_return_id","issuer_revision_id","issuer_allocation_digest",
            "source_fingerprint","linked_k1_digest","basis_digest")})
        add("Issuer basis amounts",{k:v["issuer_amount"] for k,v in result["controls"].items()})
        add("Independent recipient basis amounts",{k:v["reviewed_basis_amount"] for k,v in result["controls"].items()})
        add("Issuer-to-basis reconciliation differences",{k:v["difference"] for k,v in result["controls"].items()})
        add("Independent basis reconciliation differences",{k:v["difference"] for k,v in result["basis_source_controls"].items()})
        if result["component_reconciled"] and result["basis_result"] is not None:
            nested=build_display(result["basis_result"])
            summary.extend((k,v) for k,v in nested.summary if k!="Reconciled component")
            groups.extend(nested.groups)
    if result.get("schema")=="taxora/linked-k1-workpaper/1":
        metric("Reconciled component",result["component_reconciled"])
        metric("Linked K-1 sources",len(result["entries"]))
        if result["source_income_totals"] is not None:
            for label,key in (("Reviewed interest source total","interest"),("Reviewed ordinary dividends","ordinary_dividends"),
                              ("Reviewed qualified dividends (subset)","qualified_dividends"),
                              ("Reviewed tax-exempt interest","tax_exempt_interest")):
                metric(label,result["source_income_totals"][key])
        for e in result["entries"]:
            suffix=e["issuer_id"]+" / "+e["owner_id"]
            add("Linked Schedule K-1 - "+suffix,{v["box"]+" "+v["category"].replace("_"," "):v["amount"] for v in e["lines"]})
            add("Issuer identity and revision - "+suffix,{k:e[k] for k in ("form","issuer_return_id","document_id","issuer_sequence","source_fingerprint","disposition")})
            p=e["provenance"]
            add("Issuer calculation provenance - "+suffix,{"revision":p["issuer_revision_id"],"digest":p["allocation_digest"]})
            add("Reviewed Schedule K source identifiers - "+suffix,p["schedule_k_source_ids"])
            add("Supplemental statements - "+suffix,{str(i+1):v for i,v in enumerate(e["statement_refs"])})
            add("Unresolved issuer items - "+suffix,{v["item_id"]:v["source_id"] for v in p["unhandled_issuer_items"]})
        add("Independent reconciliation differences",{k:v["difference"] for k,v in result["controls"].items()})
    if result.get("schema")=="taxora/individual-nol-workpaper/1":
        metric("Reconciled component",result["component_reconciled"])
        if result["outputs"] is not None:
            o=result["outputs"]
            for label,key in (("Ordinary current-year NOL","ordinary_new_nol"),
                ("Excess business loss carryover","excess_business_loss_carryover"),
                ("Current-origin NOL candidate","current_origin_nol_candidate"),
                ("Prior-year NOL deduction","prior_nol_deduction"),
                ("Schedule 1 line 8a candidate","schedule1_line8a_candidate"),
                ("Total carryout candidate","total_carryout_candidate")):metric(label,o[key])
            add("Form 172 - NOL formation",result["line_candidates"],"172")
            add("Carryover with excess business loss",o["carryover_worksheet"])
            add("Prior deduction by origin year",o["used_by_vintage"])
            add("Next-year unapproved vintages",{str(v["origin_year"]):v["amount"] for v in o["next_year_candidate"]["vintages"]})
        add("Linked source digests",result["source_digests"])
        add("Independent reconciliation differences",{k:v["difference"] for k,v in result["controls"].items()})
    if result.get("schema")=="taxora/excess-business-loss-workpaper/1":
        metric("Reconciled component",result["component_reconciled"])
        if result["outputs"] is not None:
            o=result["outputs"]
            for label,key in (("Net business income or loss before 461","net_business_income_loss_before_461"),
                              ("Threshold","threshold"),("Excess business loss","excess_business_loss"),
                              ("Net business income or loss after 461","net_business_income_loss_after_461"),
                              ("Schedule 1 line 8p adjustment","schedule1_line8p_candidate"),
                              ("Form 461 required candidate","form461_required_candidate")):
                metric(label,o[key])
            metric("NOL carryover candidate",o["nol_carryover_candidate"]["amount"])
            add("Form 461 - Income, adjustments and limitation",result["line_candidates"],"461")
            add("Prior-stage suspensions (not deducted again)",{k.replace("_"," "):v for k,v in o["prior_stage_suspensions"].items()})
            add("Subsequent-year NOL evidence",o["nol_carryover_candidate"])
            add("Form 461 filing triggers",{str(i+1):v for i,v in enumerate(o["filing_triggers"])})
        add("Linked loss workpaper",{"digest":result["linked_loss_digest"]})
        add("Independent reconciliation differences",{k:v["difference"] for k,v in result["controls"].items()})
    if result.get("schema")=="taxora/ordinary-loss-limitations-workpaper/1":
        metric("Reconciled component",result["component_reconciled"])
        if result["summary"] is not None:
            for label,key in (("Basis-suspended losses","basis_suspended"),("At-risk suspended losses","at_risk_suspended"),
                              ("Passive suspended losses","passive_suspended"),("Special rental allowance","special_rental_allowance"),
                              ("Net reportable candidate","net_reportable_candidate")):
                metric(label,result["summary"][key])
            for key,a in sorted(result["activities"].items()):
                add("Activity classification - "+key,{k:a[k] for k in ("issuer_id","reporting","class","classification_source_id")})
                add("Loss limitation sequence - "+key,{k.replace("_"," "):a[k] for k in ("net_before_basis","basis_suspended","net_after_basis","at_risk_carryin","at_risk_suspended","net_after_at_risk","passive_carryin","passive_suspended","loss_allowed_after_passive","net_reportable_candidate","special_allowance_allocated")})
                if a["form6198"] is not None:add("Form 6198 - "+key,a["form6198"])
            f=result["form8582"]
            if f["passive_activity_present"]:
                add("Form 8582 - Loss and rental allowance",f["line_candidates"])
                for group,title in (("part_iv","Part IV - Active rental"),("part_v","Part V - Other passive"),("part_vi","Part VI - Special allowance"),("part_vii","Part VII - Suspended losses"),("part_viii","Part VIII - Allowed losses")):
                    for key,v in f[group].items():add("Form 8582 "+title+" - "+key,v)
        add("Independent reconciliation differences",{k:v["difference"] for k,v in result["controls"].items()})
    if result.get("schema")=="taxora/partnership-allocation-workpaper/1":
        k=result["schedule_k_candidates"]
        metric("Partners",len(result["owners"]))
        metric("Ordinary business income",result["ordinary_income"]["page_1_line_23"])
        metric("Reconciled component",result["component_reconciled"])
        add("Form 1065 - Ordinary income computation",result["ordinary_income"])
        add("Form 1065 - Normalized K-1 box totals",{key:k[key] for key in LABELS["1065-K"]},"1065-K")
        for owner,data in sorted(result["owners"].items()):
            f=data["allocation_fraction"]
            add("Partner allocation rights - "+owner,{"fraction":str(f["numerator"])+"/"+str(f["denominator"]),
                "agreement source":data["agreement_source_id"],"cash contributions":data["cash_contributions"]})
            add("Form 1065 Schedule K-1 - "+owner,{key:data["box_candidates"][key] for key in LABELS["1065-K"]},"1065-K")
            for period,amounts in data["liability_shares"].items():add("Partner liabilities - "+owner+" - "+period,amounts)
            add("Actual payment evidence - "+owner,{p["allocation_id"]:p["line"]+" "+display_value(p["amount"])+" | "+p["source_id"] for p in data["payment_evidence"]})
        add("Independent reconciliation differences",{k:v["difference"] for k,v in result["controls"].items()})
        add("Additional items requiring review",{v["item_id"]:v["source_id"] for v in result["unhandled_items"]})
    if result.get("schema")=="taxora/partnership-basis-workpaper/1":
        metric("Reconciled component",result["component_reconciled"])
        add("Linked issuer source",{"issuer":result["issuer_id"],"return":result["issuer_return_id"],
                                    "revision":result["issuer_revision_id"],"digest":result["issuer_input_digest"]})
        add("Linked Schedule K-1",result["linked_k1_candidates"],"1065-K")
        if result["outputs"] is not None:
            out=result["outputs"]
            for label,key in (("Ending outside basis","outside_basis_end"),("Distribution gain candidate","distribution_gain_candidate"),
                ("Basis-allowed losses","basis_allowed_losses"),("Suspended losses","basis_suspended_losses"),
                ("Suspended nondeductibles","nondeductible_suspended_carryout"),
                ("Guaranteed payments excluded from basis","guaranteed_payments_excluded_from_basis")):
                metric(label,out[key])
            add("Partner basis worksheet - Part I",result["part_i"],"1065-BASIS-I")
            for col,label in (("a","Current-year amounts"),("b","Prior carryforward"),("c","Total claims"),
                              ("d","Basis reductions"),("e","Suspended carryforward")):
                add("Partner basis worksheet - "+label,{k:v[col] for k,v in result["part_ii"]["lines"].items()},"1065-BASIS-II")
            add("Partner basis worksheet - Ending basis",{k:v for k,v in result["part_ii"].items() if k!="lines"},"1065-BASIS-TOTALS")
            add("Carryouts by activity and character",{v["item_id"]:display_value(v["suspended"])+" | "+v["activity_id"]+" | "+v["character_id"] for v in out["loss_items"]})
        add("Independent carryin reconciliation differences",{k:v["difference"] for k,v in result["controls"].items()})
    if result.get("schema")=="taxora/shareholder-basis-workpaper/1":
        metric("Reconciled component",result["component_reconciled"])
        if result["outputs"] is not None:
            out=result["outputs"]
            for label,key in (("Ending stock basis","stock_basis_end"),("Ending debt basis","debt_basis_end"),
                    ("Basis-allowed losses","basis_allowed_losses"),("Suspended losses","basis_suspended_losses"),
                    ("Distribution gain candidate","nondividend_distribution_capital_gain_candidate"),
                    ("Loan repayment gain candidate","formal_note_repayment_capital_gain_candidate")):
                metric(label,out[key])
            for title,key,kind in (("Form 7203 Part I - Stock basis","part_i","7203-I"),
                                   ("Form 7203 Part II - Debt basis","part_ii","7203-II")):
                data=result[key]
                if data:add(title,{k:data[k] for k in LABELS[kind] if k in data},kind)
            for col,label in (("a","Current losses"),("b","Prior suspended losses"),
                              ("c","Allowed from stock"),("d","Allowed from debt"),("e","Suspended carryout")):
                add("Form 7203 Part III - "+label,{k:v[col] for k,v in result["part_iii"].items()},"7203-III")
            add("Loss carryout by activity and character",{v["loss_id"]:display_value(v["e"])+" | "+v["activity_id"]+" | "+v["character_id"] for v in out["loss_items"]})
        add("Independent reconciliation differences",{k:v["difference"] for k,v in result["controls"].items()})
    if result.get("schema")=="taxora/scorp-allocation-workpaper/1":
        k=result["schedule_k_candidates"]
        add("Form 1120-S Schedule K - Reviewed totals",{key:k[key] for key in LABELS["1120S-K"]},"1120S-K")
        metric("Shareholders",len(result["owners"]))
        metric("Schedule K ordinary income",k["1"])
        metric("Reconciled component",result["component_reconciled"])
        for owner,data in sorted(result["owners"].items()):
            frac=data["allocation_fraction"]
            add("Ownership - "+owner,{"allocation fraction":str(frac["numerator"])+"/"+str(frac["denominator"]),
                "first allocation day shares":data["first_allocation_day_shares"],
                "last allocation day shares":data["last_allocation_day_shares"]})
            add("Form 1120-S Schedule K-1 - "+owner,{key:data["box_candidates"][key] for key in LABELS["1120S-K"]},"1120S-K")
            add("Actual payment evidence - "+owner,{p["allocation_id"]:p["line"]+" "+display_value(p["amount"])+" | "+p["source_id"] for p in data["actual_payment_evidence"]})
        add("Independent reconciliation differences",{k:v["difference"] for k,v in result["controls"].items()})
        add("Additional items requiring review",{v["item_id"]:v["source_id"] for v in result["unhandled_items"]})
    if result.get("schema")=="taxora/corporate-return-chain-workpaper/1":
        p=result["page1_line_candidates"]; j=result["schedule_j_line_candidates"]
        add("Form 1120 - Income, deductions, tax and settlement",{k:p[k] for k in LABELS["1120-P1"] if k in p},"1120-P1")
        add("Form 1120 Schedule J - Tax computation and payments",{k:j[k] for k in LABELS["1120-J"] if k in j},"1120-J")
        for label,k in (("Taxable income","30"),("Total corporate tax","31"),("Payments and credits","33"),("Balance due","35"),("Refund","37b")):
            metric(label,p.get(k))
        if result["settlement"]["penalty_uncomputed"]:metric("Penalty status","IRS to compute; settlement excludes penalty")
        ordinary=result["ordinary"]["outputs"]
        interest=ordinary["interest"]
        add("Business interest limitation",{k:v for k,v in interest.items() if type(v) in (str,bool)})
        if interest.get("form8990_lines"):add("Form 8990 - Direct corporate interest",interest["form8990_lines"])
        add("Corporate charitable deduction",{k:v for k,v in ordinary["charity"].items() if type(v) in (str,bool)})
        add("Corporate NOL",{k:v for k,v in ordinary["nol"].items() if type(v) in (str,bool)})
        add("Required support candidates",{str(i+1):v for i,v in enumerate(result["required_support_candidates"])})
    if result.get("schema") in ("taxora/corporate-reconciliation-workpaper/1","taxora/corporate-return-chain-workpaper/1"):
        # Reuse the existing dense, keyboard-operable, review-only tables.
        for period in ("opening","closing"):
            l=result["schedule_l"][period]
            add("Form 1120 Schedule L - "+period.title(),
                {k:l[k] for k in LABELS["1120-L"] if k in l},"1120-L")
        for key,kind,title in (("schedule_m1","1120-M1","Form 1120 Schedule M-1 - Book to tax"),
                               ("schedule_m2","1120-M2","Form 1120 Schedule M-2 - Retained earnings")):
            m=result[key]
            add(title,{k:m[k] for k in LABELS[kind] if k in m},kind)
        add("Book-tax difference classifications",result["difference_totals"])
        add("Schedule L supporting statement hints",{k:"Review required" for k in result["required_l_statements"]})
        add("Schedule M-2 itemization hints",{k:"Review required" for k in result["m2_itemization_required"]})
        metric("Closing assets",result["schedule_l"]["closing"]["15"])
        metric("Income before NOL and special deductions",result["schedule_m1"]["10"])
        metric("Closing unappropriated retained earnings",result["schedule_m2"]["8"])
        metric("Reconciled component",result["component_reconciled"])
    outer=result
    credit=result.get("credits") or (result if result.get("schema")=="taxora/child-credits-workpaper/1" else {})
    if result.get("tax_settlement"):result=result["tax_settlement"]
    chain=result.get("income_chain",{})
    regular=result.get("regular_tax") or (result if result.get("schema")=="taxora/regular-tax-workpaper/1" else {})
    inc=chain.get("income") or result.get("income") or (result if "social_security" in result and "1040_line_candidates" in result else {})
    ret=inc.get("retirement") or result.get("retirement") or (result if "ira_by_person" in result else {})
    ded=chain.get("deductions") or result.get("deductions") or (result if "standard" in result else {})
    sched=chain.get("schedule_a") or result.get("schedule_a") or (result if "charity" in result and "salt" in result else {})
    sales=chain.get("sales_tax") or result.get("sales_tax") or (result if "schedule_a_line5a_candidate" in result else {})
    if inc:
        l=inc["1040_line_candidates"];add("Form 1040 - Income and AGI",l,"1040")
        metric("Adjusted gross income",l.get("11a"));add("Schedule 1 - Adjustments",inc.get("schedule1_adjustment_candidates",{}))
        ss=inc.get("social_security",{});add("Social Security benefits worksheet",ss.get("line_candidates",{}),"SS")
        metric("Taxable Social Security",ss.get("taxable_benefits"))
        add("Income - Related employment tax",inc.get("payroll",{}))
        add("Income - Withholding components",inc.get("withholding_candidates",{}))
    if ret:
        add("Retirement income and withholding",ret.get("return_line_candidates",{}))
        for p,o in sorted(ret.get("ira_by_person",{}).items()):
            add("Form 8606 - "+p,o.get("line_candidates",{}),"8606")
            add("IRA basis - "+p,{k:o[k] for k in ("opening_basis","basis_recovered","ending_basis") if k in o})
        for c,o in sorted(ret.get("pensions",{}).items()):
            add("Pension Simplified Method - "+c,o.get("line_candidates",{}),"PENSION")
    if sales:add("Optional sales-tax worksheet",sales.get("lines",{}),"SALES")
    if sched:
        l=sched.get("line_candidates",{});add("Schedule A - Itemized deductions",l,"A")
        metric("Itemized deduction",l.get("17"))
    if ded:
        add("Deduction election",ded.get("standard",{}),"STD")
        add("Schedule 1-A - Additional deductions",ded.get("schedule1a",{}).get("line_candidates",{}),"1A")
        metric("Selected deduction",ded.get("standard",{}).get("selected"))
    for p,o in sorted(result.get("persons",{}).items()):
        add("Schedule SE - "+p,o.get("schedule_se",{}).get("line_candidates",{}),"SE")
        add("Excess Social Security - "+p,{k:v for k,v in o.get("excess_ss",{}).items() if type(v) is str})
    if "form8959" in result:add("Form 8959 - Additional Medicare Tax",result["form8959"].get("line_candidates",{}),"8959")
    if regular:
        l=regular["1040_line_candidates"];add("Form 1040 - Taxable income and regular tax",l,"1040")
        metric("Taxable income",l.get("15"));metric("Regular federal income tax",l.get("16"))
        q=regular.get("qbi",{})
        if q.get("required_candidate"):
            add("Form 8995 - Qualified business income deduction",q.get("line_candidates",{}),"8995")
            metric("QBI deduction",q.get("deduction"))
        w=regular.get("tax_worksheet",{})
        if w.get("line_candidates"):
            add("Qualified dividends and capital gain tax worksheet",w["line_candidates"],"QDCGT")
        add("Regular tax calculation method",{"method":w.get("method")})
    if credit:
        add("Schedule 8812 - Child and dependent credits",credit["line_candidates"],"8812")
        cr=credit["return_line_candidates"]
        metric("Child/dependent credit",cr.get("1040.19"))
        metric("Additional child tax credit",cr.get("1040.28"))
    # Corporate Schedule J has already been rendered above. Its settlement
    # record is not a Form 1040 settlement and has a different line schema.
    settlement={} if result.get("schema")=="taxora/corporate-return-chain-workpaper/1" else (result.get("settlement") or (result if result.get("schema")=="taxora/1040-settlement-workpaper/1" else {}))
    if settlement:
        l=settlement["line_candidates"];add("Form 1040 - Tax, payments and settlement",l,"1040")
        metric("Total tax",l.get("24"));metric("Refund",l.get("35a"));metric("Balance due",l.get("37"))
    rc=result.get("return_line_candidates",{})
    if rc:
        add("Return-line candidates",rc)
        metric("Self-employment tax",rc.get("schedule2.4"))
    metric("Income before QBI (unfloored)",result.get("income_before_qbi_unfloored") or chain.get("income_before_qbi_unfloored"))
    seen=set();sr_seen=set();seen_nodes=set()
    nodes=[outer,result,chain,inc,ret,ded,sched,sales,regular,credit,settlement]
    for node in nodes:
        if not node or id(node) in seen_nodes:continue
        seen_nodes.add(id(node))
        for nested_key in ("linked_loss_result","form461_result","form172_result","basis_result","loss_result","income_result","loss_nol_result","linked_income_result","individual_tax_result","tax_settlement"):
            nested_node=node.get(nested_key)
            if nested_node is not None:
                if type(nested_node) is not dict or any(nested_node.get(k) is not False for k in ("can_finalize","can_file","can_efile")):
                    raise ExampleError("Nested workpaper filing admission is not permitted.")
                nodes.append(nested_node)
        for d in node.get("diagnostics",[]):
            message=str(d.get("message","Review required."))
            if node.get("schema") in ("taxora/corporate-reconciliation-workpaper/1","taxora/corporate-return-chain-workpaper/1","taxora/scorp-allocation-workpaper/1","taxora/shareholder-basis-workpaper/1","taxora/partnership-allocation-workpaper/1","taxora/partnership-basis-workpaper/1","taxora/ordinary-loss-limitations-workpaper/1","taxora/excess-business-loss-workpaper/1","taxora/individual-nol-workpaper/1","taxora/linked-k1-workpaper/1","taxora/linked-k1-basis-workpaper/1","taxora/linked-k1-loss-workpaper/1","taxora/linked-k1-nol-chain-workpaper/1","taxora/linked-k1-income-workpaper/1","taxora/linked-k1-tax-workpaper/1"):
                message+=" ["+str(d.get("field",d.get("input_path","1120")))+"]"
                if d.get("difference") is not None:message+=" Difference: "+display_value(d["difference"])
            row=(str(d.get("code","REVIEW")),str(d.get("severity","review")),message)
            if row not in seen:seen.add(row);diagnostics.append(row)
        for key,v in node.get("input_digests",node.get("trusted_receipts",{})).items():
            row=("Reviewed digest: "+str(key),str(v))
            if row not in sr_seen:sr_seen.add(row);sources.append(row)
        if node.get("input_digest"):
            row=("Reviewed input digest",str(node["input_digest"]))
            if row not in sr_seen:sr_seen.add(row);sources.append(row)
        raw=node.get("sources",{})
        seq=raw.items() if type(raw) is dict else enumerate(raw) if type(raw) is list else ()
        for key,v in seq:
            row=("Authority: "+str(key),str(v))
            if row not in sr_seen:sr_seen.add(row);sources.append(row)
        if node.get("source"):
            row=("Authority",str(node["source"]))
            if row not in sr_seen:sr_seen.add(row);sources.append(row)
    if not diagnostics:diagnostics.append(("WORKPAPER.PARTIAL","review","Synthetic review-only calculation. Filing is disabled."))
    if not groups:raise ExampleError("Example has no supported calculation rows.")
    return Display(tuple(summary),tuple(groups),tuple(diagnostics),tuple(sources))

def filter_groups(groups,query):
    q=str(query).strip().casefold()
    if not q:return groups
    out=[]
    for name,rows in groups:
        matched=rows if q in name.casefold() else tuple(r for r in rows if any(q in str(v).casefold() for v in r))
        if matched:out.append((name,matched))
    return tuple(out)

def calculate_example(directory,key):
    request=read_example(directory,key)
    if key in ("linked-k1-tax-portfolio","linked-k1-tax-child","linked-k1-tax-nol"):
        from .linked_k1_tax import calculate
        return build_display(calculate(request,EXAMPLES[key]["review_digest"]))
    if key in ("linked-k1-income-portfolio","linked-k1-income-ordinary"):
        from .linked_k1_income import calculate
        return build_display(calculate(request,EXAMPLES[key]["review_digest"]))
    if key=="linked-k1-nol-chain":
        from .linked_k1_nol import calculate
        return build_display(calculate(request,EXAMPLES[key]["review_digest"]))
    if key in ("linked-k1-loss-stock","linked-k1-loss-partner"):
        from .linked_k1_loss import calculate
        return build_display(calculate(request,EXAMPLES[key]["review_digest"]))
    if key in ("linked-k1-basis-stock","linked-k1-basis-partner"):
        from .linked_basis import calculate
        return build_display(calculate(request,EXAMPLES[key]["review_digest"]))
    if key=="linked-k1":
        from .linked_k1 import calculate
        return build_display(calculate(request,EXAMPLES[key]["review_digest"]))
    if key=="individual-nol":
        from .individual_nol import calculate
        return build_display(calculate(request,EXAMPLES[key]["review_digest"]))
    if key=="excess-business-loss":
        from .excess_business_loss import calculate
        return build_display(calculate(request,EXAMPLES[key]["review_digest"]))
    if key=="loss-limitations":
        from .loss_limitations import calculate
        return build_display(calculate(request,EXAMPLES[key]["review_digest"]))
    if key in ("partnership-allocation","partnership-basis"):
        from .partnership_workpapers import allocate,basis
        fn=allocate if key=="partnership-allocation" else basis
        return build_display(fn(request,EXAMPLES[key]["review_digest"]))
    if key=="shareholder-basis":
        from .shareholder_basis import calculate
        return build_display(calculate(request,EXAMPLES[key]["review_digest"]))
    if key=="scorp-allocation":
        from .scorp_allocation import calculate
        return build_display(calculate(request,EXAMPLES[key]["review_digest"]))
    if key=="corporate-return-chain":
        from .corporate_chain import calculate
        return build_display(calculate(request,EXAMPLES[key]["review_digest"]))
    if key=="corporate-reconciliation":
        from .corporate_workpapers import calculate
        return build_display(calculate(request,EXAMPLES[key]["review_digest"]))
    return build_display(run(request))

def calculate_reviewed_display(path,expected_digest):
    from .reviewed_package import calculate_file,normalize_digest
    h=normalize_digest(expected_digest)
    d=build_display(calculate_file(path,h))
    return Display(d.summary,d.groups,d.diagnostics+(
        ("PACKAGE.INTEGRITY_ONLY","review","A matching request digest verifies integrity, not reviewer identity, approval, or filing readiness."),
    ),d.sources+(("Imported canonical request SHA-256",h),))


class WorkpaperViewer:
    """Asynchronous read-only inspector; never opens or writes client databases."""
    def __init__(self,parent,examples_dir=None,*,show=True):
        self.parent=parent;self.examples_dir=Path(examples_dir) if examples_dir is not None else Path(__file__).resolve().parent.parent/"examples"
        self.window=tk.Toplevel(parent);self.window.withdraw();self.window.title("Taxora | Calculation workpapers")
        self.window.geometry("1080x720");self.window.minsize(850,560);self.window.transient(parent)
        self.window.protocol("WM_DELETE_WINDOW",self.close)
        self.closed=False;self.pending=None;self.sequence=0;self.results=queue.Queue();self.display=None
        self.labels={v["label"]:k for k,v in EXAMPLES.items()}
        self.choice=tk.StringVar(self.window,value=next(iter(self.labels)))
        self.filter=tk.StringVar(self.window,value="")
        self.source_mode=tk.StringVar(self.window,value="Synthetic example | Review-only | No filing")
        self.result_mode="synthetic"
        self.status=tk.StringVar(self.window,value="Select an example or open an independently reviewed JSON request.")
        self.summary=tk.StringVar(self.window,value="No calculation selected.")
        self._build()
        if show:self.window.deiconify();self.calculate()
    def _build(self):
        f=ttk.Frame(self.window,padding=14);f.pack(fill="both",expand=True);f.columnconfigure(0,weight=1);f.rowconfigure(5,weight=1)
        ttk.Label(f,text="Calculation workpapers",style="Title.TLabel").grid(row=0,column=0,sticky="w")
        ttk.Label(f,textvariable=self.source_mode,style="Warning.TLabel").grid(row=1,column=0,sticky="w",pady=(3,12))
        bar=ttk.Frame(f);bar.grid(row=2,column=0,sticky="ew");bar.columnconfigure(1,weight=1)
        ttk.Label(bar,text="Example").grid(row=0,column=0,padx=(0,8))
        self.combo=ttk.Combobox(bar,textvariable=self.choice,values=tuple(self.labels),state="readonly")
        self.combo.grid(row=0,column=1,sticky="ew")
        self.button=ttk.Button(bar,text="Calculate",style="Primary.TButton",command=self.calculate)
        self.button.grid(row=0,column=2,padx=(8,0))
        self.open_button=ttk.Button(bar,text="Open reviewed JSON",command=self.open_reviewed)
        self.open_button.grid(row=0,column=3,padx=(8,0))
        self.clear_button=ttk.Button(bar,text="Clear results",command=self.clear_results)
        self.clear_button.grid(row=0,column=4,padx=(8,0))
        self.evidence_button=ttk.Button(bar,text="Return evidence",command=self.open_return_evidence)
        self.evidence_button.grid(row=0,column=5,padx=(8,0))
        ttk.Label(f,textvariable=self.summary,style="Heading.TLabel",wraplength=950).grid(row=3,column=0,sticky="ew",pady=(13,8))
        search=ttk.Frame(f);search.grid(row=4,column=0,sticky="ew",pady=(0,8));search.columnconfigure(1,weight=1)
        ttk.Label(search,text="Find a line").grid(row=0,column=0,padx=(0,8))
        ttk.Entry(search,textvariable=self.filter).grid(row=0,column=1,sticky="ew")
        ttk.Button(search,text="Clear",command=lambda:self.filter.set("")).grid(row=0,column=2,padx=(6,0))
        self.filter.trace_add("write",lambda *_:self.render_lines())
        tabs=ttk.Notebook(f);tabs.grid(row=5,column=0,sticky="nsew")
        self.lines=self._tree(tabs,"Calculations",(("description","Description",430),("amount","Value",170)),220)
        self.review=self._tree(tabs,"Review",(("severity","Severity",95),("message","Review requirement",650)),240)
        self.sources=self._tree(tabs,"Sources and digests",(("value","Source or digest",700),),220)
        ttk.Label(f,textvariable=self.status,style="Muted.TLabel",wraplength=950).grid(row=6,column=0,sticky="ew",pady=(8,0))
        self.window.bind("<Escape>",lambda event:self.close())
    def _tree(self,tabs,title,columns,first_width):
        frame=ttk.Frame(tabs,padding=(4,8));tabs.add(frame,text=title)
        frame.columnconfigure(0,weight=1);frame.rowconfigure(0,weight=1)
        tree=ttk.Treeview(frame,columns=tuple(c[0] for c in columns),show="tree headings",selectmode="browse")
        tree.heading("#0",text="Workpaper / Line" if title=="Calculations" else "Item")
        tree.column("#0",width=first_width,minwidth=100,stretch=False)
        for key,label,width in columns:
            tree.heading(key,text=label);tree.column(key,width=width,minwidth=80,anchor="e" if key=="amount" else "w",stretch=key!="amount")
        tree.grid(row=0,column=0,sticky="nsew")
        y=ttk.Scrollbar(frame,orient="vertical",command=tree.yview);y.grid(row=0,column=1,sticky="ns")
        x=ttk.Scrollbar(frame,orient="horizontal",command=tree.xview);x.grid(row=1,column=0,sticky="ew")
        tree.configure(yscrollcommand=y.set,xscrollcommand=x.set)
        tree.bind("<Control-c>",lambda event:self._copy(tree))
        return tree
    def _copy(self,tree):
        sel=tree.selection()
        if sel:
            item=tree.item(sel[0]);s="\t".join([item["text"],*map(str,item["values"])])
            self.window.clipboard_clear();self.window.clipboard_append(s)
        return "break"
    def _set_busy(self,busy):
        state=["disabled"] if busy else ["!disabled"]
        for widget in (self.button,self.open_button,self.clear_button,self.evidence_button):widget.state(state)
        self.combo.state(["disabled"] if busy else ["!disabled","readonly"])
    def _clear_display(self):
        self.display=None;self.render_lines()
        for t in (self.review,self.sources):t.delete(*t.get_children())
    def clear_results(self):
        if self.closed or self.pending is not None:return
        self._clear_display()
        self.result_mode="synthetic"
        self.source_mode.set("No active workpaper | Review-only | No filing")
        self.summary.set("No calculation selected.")
        self.status.set("Results cleared from the Workpapers window.")
    def calculate(self):
        if self.closed or self.pending is not None:return
        key=self.labels.get(self.choice.get())
        if key is None:return
        self._start_calculation(lambda:calculate_example(self.examples_dir,key),"synthetic")
    def open_return_evidence(self):
        if self.closed or self.pending is not None:return
        from .return_evidence_viewer import ReturnEvidenceViewer
        existing=getattr(self,"_return_evidence_viewer",None)
        if existing is not None and existing.raise_window():return
        self._return_evidence_viewer=ReturnEvidenceViewer(self.parent)

    def open_reviewed(self):
        if self.closed or self.pending is not None:return
        from .reviewed_package import normalize_digest,ReviewedPackageError
        name=filedialog.askopenfilename(parent=self.window,title="Open reviewed workpaper request",
            filetypes=(("JSON request","*.json"),("All files","*.*")))
        if not name:return
        expected=simpledialog.askstring("Expected request integrity digest",
            "Enter the canonical JSON SHA-256 from a separate review record.\nA matching digest is not approval or authorization.",
            parent=self.window)
        if expected is None:return
        try:h=normalize_digest(expected)
        except ReviewedPackageError as exc:self.status.set(str(exc));return
        self._start_calculation(lambda:calculate_reviewed_display(Path(name),h),"external")
    def _start_calculation(self,compute,mode):
        if self.closed or self.pending is not None:return
        self.sequence+=1;generation=self.sequence;self.result_mode=mode
        self.source_mode.set("Imported reviewed request | Integrity check only | No filing" if mode=="external" else "Synthetic example | Review-only | No filing")
        self._clear_display();self.summary.set("Calculating reviewed workpaper...")
        self.status.set("Recomputing in memory; no client files or results are written.")
        self._set_busy(True)
        def job():
            try:d=compute();self.results.put((generation,d,None))
            except Exception:
                self.results.put((generation,None,"Calculation unavailable. Verify the request, expected digest, and supported workpaper scope."))
        threading.Thread(target=job,name="Taxora reviewed workpaper",daemon=True).start()
        self.pending=self.window.after(70,self._poll)
    def _poll(self):
        self.pending=None
        if self.closed:return
        try:g,d,error=self.results.get_nowait()
        except queue.Empty:self.pending=self.window.after(70,self._poll);return
        if g!=self.sequence:return
        self._set_busy(False)
        if error:self.summary.set("Calculation unavailable");self.status.set(error);return
        self.show_result(d)
    def show_result(self,d):
        self.display=d
        self.summary.set("    |    ".join(k+": "+v for k,v in d.summary) or "Reviewed calculation results")
        self.render_lines()
        for t in (self.review,self.sources):t.delete(*t.get_children())
        for code,severity,msg in d.diagnostics:self.review.insert("","end",text=code,values=(severity,msg))
        for name,value in d.sources:self.sources.insert("","end",text=name,values=(value,))
        self.status.set("Imported request recomputed. Matching digest is not approval; no client files written." if self.result_mode=="external" else
                        "Calculation complete. Review-only output; client files and filing remain unchanged.")
    def render_lines(self):
        self.lines.delete(*self.lines.get_children())
        if self.display is None:return
        for name,rows in filter_groups(self.display.groups,self.filter.get()):
            g=self.lines.insert("","end",text=name,open=True)
            for line,label,value in rows:self.lines.insert(g,"end",text=line,values=(label,value))
    def raise_window(self):
        if self.closed or not self.window.winfo_exists():return False
        self.window.deiconify();self.window.lift();self.window.focus_set();return True
    def close(self):
        if self.closed:return
        self.closed=True;self.sequence+=1
        if self.pending is not None:
            try:self.window.after_cancel(self.pending)
            except tk.TclError:pass
        self.pending=None
        if self.window.winfo_exists():self.window.destroy()
