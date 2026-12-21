package com.taxora.mobile.tax

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class TaxCalculatorTest {

    private fun success(inputs: EstimateInputs): EstimateResult {
        val outcome = calculateEstimate(inputs)
        assertTrue("Expected a valid estimate, got $outcome", outcome is EstimateOutcome.Success)
        return (outcome as EstimateOutcome.Success).result
    }

    @Test
    fun singleWages60kUsesExactIrsTaxTable() {
        val result = success(EstimateInputs(filingStatus = FilingStatus.SINGLE, wages = "60000"))
        assertEquals(60_000_00L, result.agiCents)
        assertEquals(15_750_00L, result.standardDeductionCents)
        assertEquals(44_250_00L, result.taxableIncomeCents)
        assertEquals(5_075_00L, result.totalTaxCents)
        assertTrue(result.usedTaxTable)
    }

    @Test
    fun marriedJointWithQualifiedDividendsAndGain() {
        val result = success(
            EstimateInputs(
                filingStatus = FilingStatus.MARRIED_JOINT,
                wages = "150000",
                interest = "5000",
                ordinaryDividends = "12000",
                qualifiedDividends = "10000",
                longTermGain = "20000"
            )
        )
        assertEquals(187_000_00L, result.agiCents)
        assertEquals(31_500_00L, result.standardDeductionCents)
        assertEquals(155_500_00L, result.taxableIncomeCents)
        assertEquals(21_938_00L, result.totalTaxCents)
        assertFalse(result.usedTaxTable)
        assertEquals(22, result.marginalRatePercent)
    }

    @Test
    fun singleIncomeAbove100kUsesRateSchedule() {
        val result = success(EstimateInputs(filingStatus = FilingStatus.SINGLE, wages = "140000"))
        assertEquals(124_250_00L, result.taxableIncomeCents)
        assertEquals(22_667_00L, result.totalTaxCents)
        assertFalse(result.usedTaxTable)
    }

    @Test
    fun capitalLossIsLimitedTo3000ForSingle() {
        val result = success(
            EstimateInputs(
                filingStatus = FilingStatus.SINGLE,
                wages = "50000",
                longTermGain = "10000",
                longTermIsLoss = true
            )
        )
        assertEquals(47_000_00L, result.agiCents)
        assertEquals(31_250_00L, result.taxableIncomeCents)
        assertEquals(3_515_00L, result.totalTaxCents)
        assertTrue(result.capitalLossLimited)
    }

    @Test
    fun blankFieldsMeanZero() {
        val result = success(EstimateInputs())
        assertEquals(0L, result.agiCents)
        assertEquals(0L, result.totalTaxCents)
    }

    @Test
    fun qualifiedDividendsCannotExceedOrdinaryDividends() {
        val outcome = calculateEstimate(
            EstimateInputs(ordinaryDividends = "100", qualifiedDividends = "200")
        )
        assertTrue(outcome is EstimateOutcome.Invalid)
        val errors = (outcome as EstimateOutcome.Invalid).errors
        assertEquals(
            "Qualified dividends cannot be more than ordinary dividends.",
            errors.qualifiedDividends
        )
    }

    @Test
    fun malformedAmountsReturnFieldErrors() {
        val outcome = calculateEstimate(
            EstimateInputs(wages = "12.345", interest = "abc", longTermGain = "10..0")
        )
        assertTrue(outcome is EstimateOutcome.Invalid)
        val errors = (outcome as EstimateOutcome.Invalid).errors
        assertTrue(errors.wages != null)
        assertTrue(errors.interest != null)
        assertTrue(errors.longTermGain != null)
    }

    @Test
    fun parsingAndFormattingMoney() {
        assertEquals(1_234_567L, parseMoneyCents("12,345.67"))
        assertEquals(4_250_000L, parseMoneyCents("42500", allowNegative = true))
        assertEquals(0L, parseMoneyCents("") ?: -1L)
        assertNull(parseMoneyCents("-5"))
        assertEquals("-1.50", formatCents(-150).replace("\$", ""))
        assertEquals("\$12,345.67", formatCents(1_234_567L))
    }
}
