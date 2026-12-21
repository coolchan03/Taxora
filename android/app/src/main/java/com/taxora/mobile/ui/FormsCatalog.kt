package com.taxora.mobile.ui

enum class FormCategory(val label: String) {
    INDIVIDUAL("Individual"),
    BUSINESS("Business"),
    CREDITS("Credits")
}

data class TaxForm(
    val code: String,
    val title: String,
    val category: FormCategory,
    val summary: String,
    val details: String
)

/**
 * Reference catalogue shown in the debug build. It describes forms that the
 * desktop Taxora engine covers. The Android build does not fill PDFs yet.
 */
val TaxoraForms: List<TaxForm> = listOf(
    TaxForm(
        code = "1040",
        title = "U.S. Individual Income Tax Return",
        category = FormCategory.INDIVIDUAL,
        summary = "Main federal return for wages, interest, dividends, gains and deductions.",
        details = "The Android estimate uses the same 2025 standard deductions, IRS tax table, rate schedule and qualified dividend/capital gain worksheet as taxora/individual_regular_tax.py. Full Form 1040 assembly, credits and PDF printing remain in the desktop app."
    ),
    TaxForm(
        code = "Schedule 1",
        title = "Additional Income and Adjustments to Income",
        category = FormCategory.INDIVIDUAL,
        summary = "Extra income such as business income, unemployment and rentals, plus adjustments.",
        details = "The desktop engine maps Schedule 1 lines and carries them to Form 1040. The Android estimate does not include Schedule 1 income or adjustments yet."
    ),
    TaxForm(
        code = "Schedule 2",
        title = "Additional Taxes",
        category = FormCategory.INDIVIDUAL,
        summary = "Alternative minimum tax and other additional taxes.",
        details = "Desktop Taxora supports Form 6251 AMT and several additional tax paths. The Android estimate excludes AMT and other additional taxes."
    ),
    TaxForm(
        code = "Schedule 3",
        title = "Additional Credits and Payments",
        category = FormCategory.INDIVIDUAL,
        summary = "Education credits, foreign tax credit, estimated payments and other items.",
        details = "The desktop engine maps many federal credits and payments. The Android estimate stops at tax before credits and does not include withholding or estimated payments."
    ),
    TaxForm(
        code = "Schedule A",
        title = "Itemized Deductions",
        category = FormCategory.INDIVIDUAL,
        summary = "Medical expenses, state and local taxes, mortgage interest and charitable gifts.",
        details = "Itemized deductions are handled by the desktop engine. The Android estimate uses the 2025 standard deduction only."
    ),
    TaxForm(
        code = "Schedule B",
        title = "Interest and Ordinary Dividends",
        category = FormCategory.INDIVIDUAL,
        summary = "Interest and dividend detail, including foreign accounts and trusts.",
        details = "The desktop engine builds Schedule B from interest and dividend inputs. The Android estimate takes interest and dividend totals directly."
    ),
    TaxForm(
        code = "Schedule C",
        title = "Profit or Loss from Business",
        category = FormCategory.BUSINESS,
        summary = "Sole proprietor business income and expenses.",
        details = "Schedule C calculations and printing are in the desktop app. They are not part of the Android estimate yet."
    ),
    TaxForm(
        code = "Schedule D",
        title = "Capital Gains and Losses",
        category = FormCategory.INDIVIDUAL,
        summary = "Short-term and long-term sales, carryovers and capital gain tax.",
        details = "The desktop engine supports Schedule D and the related tax worksheets. The Android estimate asks for one net long-term gain or loss and applies the 2025 capital loss limit."
    ),
    TaxForm(
        code = "Schedule SE",
        title = "Self-Employment Tax",
        category = FormCategory.BUSINESS,
        summary = "Social Security and Medicare tax for self-employed filers.",
        details = "Self-employment tax is calculated in the desktop app. The Android estimate does not include self-employment tax."
    ),
    TaxForm(
        code = "1041",
        title = "U.S. Income Tax Return for Estates and Trusts",
        category = FormCategory.BUSINESS,
        summary = "Income, deductions, Schedule A and Schedule B for estates and trusts.",
        details = "The desktop engine covers Form 1041 calculations, Schedule A, Schedule B derivation and PDF printing. Android support is not implemented in this debug build."
    ),
    TaxForm(
        code = "1065",
        title = "U.S. Return of Partnership Income",
        category = FormCategory.BUSINESS,
        summary = "Partnership income, deductions, Schedule K and partner K-1s.",
        details = "Partnership returns, K-1 allocation and printing live in the desktop app. The Android build is a client and estimate companion for now."
    ),
    TaxForm(
        code = "1120",
        title = "U.S. Corporation Income Tax Return",
        category = FormCategory.BUSINESS,
        summary = "C corporation income, balance sheet, Schedule C and Schedule K.",
        details = "The desktop engine supports Form 1120 calculations and printing, including Schedule C and Schedule K. It is not included in the Android debug build."
    ),
    TaxForm(
        code = "1120-S",
        title = "U.S. Income Tax Return for an S Corporation",
        category = FormCategory.BUSINESS,
        summary = "S corporation income, Schedule K, K-1s and shareholder allocations.",
        details = "S corporation calculations and K-1 printing are in the desktop app. The Android build does not calculate 1120-S returns yet."
    ),
    TaxForm(
        code = "4562",
        title = "Depreciation and Amortization",
        category = FormCategory.BUSINESS,
        summary = "Depreciation, section 179, bonus depreciation and listed property.",
        details = "Desktop Taxora covers Form 4562 parts and later recovery years. Depreciation is not part of the Android estimate."
    ),
    TaxForm(
        code = "6251",
        title = "Alternative Minimum Tax - Individuals",
        category = FormCategory.INDIVIDUAL,
        summary = "AMT exemption, phase-out and tentative minimum tax.",
        details = "Form 6251 is implemented in the desktop engine for 2024 through 2026. The Android estimate excludes AMT."
    ),
    TaxForm(
        code = "8863",
        title = "Education Credits",
        category = FormCategory.CREDITS,
        summary = "American Opportunity Credit and Lifetime Learning Credit.",
        details = "Education credits are supported in the desktop app. The Android estimate displays tax before credits."
    ),
    TaxForm(
        code = "8889",
        title = "Health Savings Accounts",
        category = FormCategory.CREDITS,
        summary = "HSA contributions, distributions and additional tax.",
        details = "HSA calculations are handled in the desktop engine. They are not included in the Android estimate."
    ),
    TaxForm(
        code = "8949",
        title = "Sales and Other Dispositions of Capital Assets",
        category = FormCategory.INDIVIDUAL,
        summary = "Detail for investment sales grouped by holding period.",
        details = "The desktop app maps Form 8949 and carries results to Schedule D. The Android estimate accepts only a net long-term gain or loss."
    )
)
