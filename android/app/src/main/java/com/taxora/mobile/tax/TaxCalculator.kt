package com.taxora.mobile.tax

import java.util.Locale
import kotlin.math.abs

/** Federal filing statuses shown in the Android estimate. */
enum class FilingStatus(val label: String, val shortLabel: String) {
    SINGLE("Single", "Single"),
    MARRIED_JOINT("Married filing jointly", "MFJ"),
    MARRIED_SEPARATE("Married filing separately", "MFS"),
    HEAD_OF_HOUSEHOLD("Head of household", "HOH")
}

/**
 * Raw form values for the federal estimate. Money values stay as typed text so
 * blank fields are distinct from zero, as in the desktop app.
 */
data class EstimateInputs(
    val clientName: String = "",
    val filingStatus: FilingStatus = FilingStatus.SINGLE,
    val wages: String = "",
    val interest: String = "",
    val ordinaryDividends: String = "",
    val qualifiedDividends: String = "",
    val longTermGain: String = "",
    val longTermIsLoss: Boolean = false
)

data class FieldErrors(
    val wages: String? = null,
    val interest: String? = null,
    val ordinaryDividends: String? = null,
    val qualifiedDividends: String? = null,
    val longTermGain: String? = null
) {
    val hasErrors: Boolean
        get() = wages != null || interest != null || ordinaryDividends != null ||
            qualifiedDividends != null || longTermGain != null
}

data class EstimateResult(
    val filingStatus: FilingStatus,
    val agiCents: Long,
    val standardDeductionCents: Long,
    val taxableIncomeCents: Long,
    val totalTaxCents: Long,
    val effectiveRatePercent: Double,
    val marginalRatePercent: Int,
    val usedTaxTable: Boolean,
    val capitalLossLimited: Boolean,
    val qualifiedDividendsCents: Long,
    val preferentialGainCents: Long
)

sealed interface EstimateOutcome {
    data class Success(val result: EstimateResult) : EstimateOutcome
    data class Invalid(val errors: FieldErrors) : EstimateOutcome
}

private data class HighBracket(
    val upperDollars: Int?,
    val percent: Int,
    val subtractCents: Long
)

private val HIGH_BRACKETS: Map<FilingStatus, List<HighBracket>> = mapOf(
    FilingStatus.SINGLE to listOf(
        HighBracket(103350, 22, 508600L),
        HighBracket(197300, 24, 715300L),
        HighBracket(250525, 32, 2293700L),
        HighBracket(626350, 35, 3045275L),
        HighBracket(null, 37, 4297975L)
    ),
    FilingStatus.MARRIED_JOINT to listOf(
        HighBracket(206700, 22, 1017200L),
        HighBracket(394600, 24, 1430600L),
        HighBracket(501050, 32, 4587400L),
        HighBracket(751600, 35, 6090550L),
        HighBracket(null, 37, 7593750L)
    ),
    FilingStatus.MARRIED_SEPARATE to listOf(
        HighBracket(103350, 22, 508600L),
        HighBracket(197300, 24, 715300L),
        HighBracket(250525, 32, 2293700L),
        HighBracket(375800, 35, 3045275L),
        HighBracket(null, 37, 3796875L)
    ),
    FilingStatus.HEAD_OF_HOUSEHOLD to listOf(
        HighBracket(103350, 22, 682500L),
        HighBracket(197300, 24, 889200L),
        HighBracket(250500, 32, 2467600L),
        HighBracket(626350, 35, 3219100L),
        HighBracket(null, 37, 4471800L)
    )
)

private val BRACKET_TOPS: Map<FilingStatus, IntArray> = mapOf(
    FilingStatus.SINGLE to intArrayOf(11925, 48475, 103350, 197300, 250525, 626350),
    FilingStatus.MARRIED_JOINT to intArrayOf(23850, 96950, 206700, 394600, 501050, 751600),
    FilingStatus.MARRIED_SEPARATE to intArrayOf(11925, 48475, 103350, 197300, 250525, 375800),
    FilingStatus.HEAD_OF_HOUSEHOLD to intArrayOf(17000, 64850, 103350, 197300, 250500, 626350)
)

private val RATES = intArrayOf(10, 12, 22, 24, 32, 35, 37)

private const val AMOUNT_ERROR = "Enter a dollar amount, for example 42500 or 42500.00."

/** Parse typed dollars into exact cents. Blank input means zero. */
fun parseMoneyCents(raw: String, allowNegative: Boolean = false): Long? {
    val cleaned = raw.trim().replace("\$", "").replace(",", "")
    if (cleaned.isEmpty()) return 0L
    var s = cleaned
    var negative = false
    if (s.startsWith("-")) {
        if (!allowNegative) return null
        negative = true
        s = s.substring(1)
    }
    if (s.isEmpty()) return null
    val parts = s.split(".")
    if (parts.size > 2) return null
    val whole = parts[0]
    val fraction = if (parts.size == 2) parts[1] else ""
    if (whole.isEmpty() || whole.length > 9 || !whole.all { it.isDigit() }) return null
    if (fraction.length > 2 || !fraction.all { it.isDigit() }) return null
    val dollars = whole.toLongOrNull() ?: return null
    val centsPart = fraction.padEnd(2, '0').ifEmpty { "00" }.toLongOrNull() ?: return null
    val cents = dollars * 100L + centsPart
    return if (negative) -cents else cents
}

/** Format cents with a dollar sign and US thousands separators. */
fun formatCents(cents: Long): String {
    val absolute = abs(cents)
    val dollars = absolute / 100L
    val remainder = absolute % 100L
    val grouped = String.format(Locale.US, "%,d", dollars)
    val sign = if (cents < 0) "-\$" else "\$"
    return sign + grouped + "." + remainder.toString().padStart(2, '0')
}

fun formatPercent(value: Double): String = String.format(Locale.US, "%.1f%%", value)

/** Run the 2025 federal estimate and return either the result or field errors. */
fun calculateEstimate(inputs: EstimateInputs): EstimateOutcome {
    val wages = parseMoneyCents(inputs.wages)
    val interest = parseMoneyCents(inputs.interest)
    val ordinary = parseMoneyCents(inputs.ordinaryDividends)
    val qualified = parseMoneyCents(inputs.qualifiedDividends)
    val longTerm = parseMoneyCents(inputs.longTermGain)

    var errors = FieldErrors()
    if (wages == null) errors = errors.copy(wages = AMOUNT_ERROR)
    if (interest == null) errors = errors.copy(interest = AMOUNT_ERROR)
    if (ordinary == null) errors = errors.copy(ordinaryDividends = AMOUNT_ERROR)
    if (qualified == null) errors = errors.copy(qualifiedDividends = AMOUNT_ERROR)
    if (longTerm == null) errors = errors.copy(longTermGain = AMOUNT_ERROR)
    if (qualified != null && ordinary != null && qualified > ordinary) {
        errors = errors.copy(
            qualifiedDividends = "Qualified dividends cannot be more than ordinary dividends."
        )
    }
    if (errors.hasErrors || wages == null || interest == null || ordinary == null ||
        qualified == null || longTerm == null
    ) {
        return EstimateOutcome.Invalid(errors)
    }

    val status = inputs.filingStatus
    val limitCents = if (status == FilingStatus.MARRIED_SEPARATE) 150_000L else 300_000L
    val signedLongTerm = if (inputs.longTermIsLoss) -longTerm else longTerm
    val capitalLossLimited = signedLongTerm < -limitCents
    val netCapitalGain = maxOf(signedLongTerm, -limitCents)

    val agiCents = wages + interest + ordinary + netCapitalGain
    val deductionCents = standardDeductionCents(status)
    val taxableCents = maxOf(0L, agiCents - deductionCents)
    val preferentialGain = maxOf(0L, netCapitalGain)
    val totalTaxCents = preferentialTax(taxableCents, qualified, preferentialGain, status)
    val usedTaxTable = taxableCents < 10_000_000L
    val effectiveRate = if (agiCents > 0) {
        totalTaxCents.toDouble() / agiCents.toDouble() * 100.0
    } else {
        0.0
    }

    return EstimateOutcome.Success(
        EstimateResult(
            filingStatus = status,
            agiCents = agiCents,
            standardDeductionCents = deductionCents,
            taxableIncomeCents = taxableCents,
            totalTaxCents = totalTaxCents,
            effectiveRatePercent = effectiveRate,
            marginalRatePercent = marginalRatePercent(taxableCents, status),
            usedTaxTable = usedTaxTable,
            capitalLossLimited = capitalLossLimited,
            qualifiedDividendsCents = qualified,
            preferentialGainCents = preferentialGain
        )
    )
}

fun standardDeductionCents(status: FilingStatus): Long = when (status) {
    FilingStatus.SINGLE, FilingStatus.MARRIED_SEPARATE -> 1_575_000L
    FilingStatus.MARRIED_JOINT -> 3_150_000L
    FilingStatus.HEAD_OF_HOUSEHOLD -> 2_362_500L
}

private fun taxTableColumn(status: FilingStatus): Int = when (status) {
    FilingStatus.SINGLE -> 2
    FilingStatus.MARRIED_JOINT -> 3
    FilingStatus.MARRIED_SEPARATE -> 4
    FilingStatus.HEAD_OF_HOUSEHOLD -> 5
}

private fun zeroRateTopCents(status: FilingStatus): Long = when (status) {
    FilingStatus.SINGLE, FilingStatus.MARRIED_SEPARATE -> 4_835_000L
    FilingStatus.MARRIED_JOINT -> 9_670_000L
    FilingStatus.HEAD_OF_HOUSEHOLD -> 6_475_000L
}

private fun fifteenRateTopCents(status: FilingStatus): Long = when (status) {
    FilingStatus.SINGLE -> 53_340_000L
    FilingStatus.MARRIED_JOINT -> 60_005_000L
    FilingStatus.MARRIED_SEPARATE -> 30_000_000L
    FilingStatus.HEAD_OF_HOUSEHOLD -> 56_670_000L
}

private fun marginalRatePercent(taxableCents: Long, status: FilingStatus): Int {
    val tops = BRACKET_TOPS.getValue(status)
    for (index in tops.indices) {
        if (taxableCents <= tops[index] * 100L) return RATES[index]
    }
    return RATES.last()
}

/** Half-up rate, the same integer rounding as individual_payroll.rate. */
private fun rate(n: Long, percent: Int, denominator: Int): Long =
    (2L * n * percent + denominator) / (2L * denominator)

/**
 * Ordinary tax from the exact 2025 IRS tax table below $100,000 taxable income,
 * and from the 2025 Tax Computation Worksheet above it.
 */
internal fun ordinaryTax(taxableCents: Long, status: FilingStatus): Long {
    if (taxableCents < 10_000_000L) {
        val row = lookupTableRow(taxableCents)
        return row[taxTableColumn(status)] * 100L
    }
    for (bracket in HIGH_BRACKETS.getValue(status)) {
        if (bracket.upperDollars == null || taxableCents <= bracket.upperDollars * 100L) {
            val due = rate(taxableCents, bracket.percent, 100) - bracket.subtractCents
            return maxOf(0L, due)
        }
    }
    error("No 2025 tax bracket matched taxable income.")
}

private fun lookupTableRow(taxableCents: Long): IntArray {
    val rows = TaxTable2025.rows
    var low = 0
    var high = rows.lastIndex
    while (low <= high) {
        val mid = (low + high) ushr 1
        val row = rows[mid]
        when {
            taxableCents < row[0] * 100L -> high = mid - 1
            taxableCents >= row[1] * 100L -> low = mid + 1
            else -> return row
        }
    }
    error("Taxable income is outside the 2025 IRS tax table.")
}

/**
 * Qualified dividends and capital gain worksheet, ported from
 * taxora/individual_regular_tax.py preferential_tax.
 */
internal fun preferentialTax(
    taxableCents: Long,
    qualifiedDividendsCents: Long,
    netCapitalGainCents: Long,
    status: FilingStatus
): Long {
    val allTax = ordinaryTax(taxableCents, status)
    val q = maxOf(0L, qualifiedDividendsCents)
    val g = maxOf(0L, netCapitalGainCents)
    if (taxableCents <= 0L || q + g == 0L) return allTax

    val l1 = taxableCents
    val l2 = q
    val l3 = g
    val l4 = l2 + l3
    val l5 = maxOf(0L, l1 - l4)
    val l6 = zeroRateTopCents(status)
    val l7 = minOf(l1, l6)
    val l8 = minOf(l5, l7)
    val l9 = l7 - l8
    val l10 = minOf(l1, l4)
    val l11 = l9
    val l12 = l10 - l11
    val l13 = fifteenRateTopCents(status)
    val l14 = minOf(l1, l13)
    val l15 = l5 + l9
    val l16 = maxOf(0L, l14 - l15)
    val l17 = minOf(l12, l16)
    val l18 = rate(l17, 15, 100)
    val l19 = l9 + l17
    val l20 = l10 - l19
    val l21 = rate(l20, 20, 100)
    val l22 = ordinaryTax(l5, status)
    val l23 = l18 + l21 + l22
    val l24 = allTax
    return minOf(l23, l24)
}
