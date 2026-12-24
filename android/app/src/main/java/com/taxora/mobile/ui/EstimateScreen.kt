package com.taxora.mobile.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Calculate
import androidx.compose.material.icons.outlined.Check
import androidx.compose.material.icons.outlined.Info
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FilterChipDefaults
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.taxora.mobile.tax.EstimateInputs
import com.taxora.mobile.tax.EstimateResult
import com.taxora.mobile.tax.FieldErrors
import com.taxora.mobile.tax.formatCents
import com.taxora.mobile.tax.formatPercent

@Composable
fun EstimateScreen(
    inputs: EstimateInputs,
    result: EstimateResult?,
    errors: FieldErrors,
    onInputsChange: (EstimateInputs) -> Unit,
    onCalculate: () -> Unit,
    onEdit: () -> Unit,
    onBack: () -> Unit
) {
    val handleBack = if (result != null) onEdit else onBack
    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TaxoraTopBar(
                title = if (result == null) "Federal estimate" else "Estimate result",
                subtitle = "Tax year 2025",
                onBack = handleBack
            )
        }
    ) { innerPadding ->
        if (result == null) {
            EstimateForm(
                inputs = inputs,
                errors = errors,
                onInputsChange = onInputsChange,
                onCalculate = onCalculate,
                modifier = Modifier.padding(innerPadding)
            )
        } else {
            EstimateResultContent(
                inputs = inputs,
                result = result,
                onEdit = onEdit,
                onDone = onBack,
                modifier = Modifier.padding(innerPadding)
            )
        }
    }
}

@Composable
private fun EstimateForm(
    inputs: EstimateInputs,
    errors: FieldErrors,
    onInputsChange: (EstimateInputs) -> Unit,
    onCalculate: () -> Unit,
    modifier: Modifier = Modifier
) {
    Column(
        modifier = modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 20.dp)
            .padding(top = 8.dp, bottom = 28.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        if (inputs.clientName.isNotBlank()) {
            Text(
                text = "Estimate for ${inputs.clientName}",
                style = MaterialTheme.typography.titleMedium,
                color = MaterialTheme.colorScheme.primary
            )
        }

        Column {
            Text(text = "Filing status", style = MaterialTheme.typography.titleMedium)
            Spacer(Modifier.height(8.dp))
            FilingStatusSelector(
                selected = inputs.filingStatus,
                onSelect = { onInputsChange(inputs.copy(filingStatus = it)) }
            )
        }

        Column {
            Text(text = "Income", style = MaterialTheme.typography.titleMedium)
            Spacer(Modifier.height(4.dp))
            Text(
                text = "Leave a field blank if it is \$0. Enter whole dollars or cents.",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
        }

        AmountField(
            label = "Wages, salaries and tips (W-2)",
            value = inputs.wages,
            onValueChange = { onInputsChange(inputs.copy(wages = it)) },
            error = errors.wages
        )
        AmountField(
            label = "Taxable interest",
            value = inputs.interest,
            onValueChange = { onInputsChange(inputs.copy(interest = it)) },
            error = errors.interest
        )
        AmountField(
            label = "Ordinary dividends",
            value = inputs.ordinaryDividends,
            onValueChange = { onInputsChange(inputs.copy(ordinaryDividends = it)) },
            error = errors.ordinaryDividends
        )
        AmountField(
            label = "Qualified dividends (part of ordinary dividends)",
            value = inputs.qualifiedDividends,
            onValueChange = { onInputsChange(inputs.copy(qualifiedDividends = it)) },
            error = errors.qualifiedDividends
        )
        Column {
            AmountField(
                label = "Net long-term capital gain",
                value = inputs.longTermGain,
                onValueChange = { onInputsChange(inputs.copy(longTermGain = it)) },
                error = errors.longTermGain
            )
            Spacer(Modifier.height(2.dp))
            FilterChip(
                selected = inputs.longTermIsLoss,
                onClick = { onInputsChange(inputs.copy(longTermIsLoss = !inputs.longTermIsLoss)) },
                label = { Text("This amount is a loss") },
                leadingIcon = if (inputs.longTermIsLoss) {
                    {
                        Icon(
                            imageVector = Icons.Outlined.Check,
                            contentDescription = null,
                            modifier = Modifier.size(18.dp)
                        )
                    }
                } else {
                    null
                },
                modifier = Modifier.heightIn(min = 40.dp),
                colors = FilterChipDefaults.filterChipColors(
                    selectedContainerColor = MaterialTheme.colorScheme.primaryContainer,
                    selectedLabelColor = MaterialTheme.colorScheme.onPrimaryContainer,
                    selectedLeadingIconColor = MaterialTheme.colorScheme.onPrimaryContainer
                )
            )
        }

        NoticeCard(
            text = "Estimate only. Standard deduction only. Credits, itemized deductions, AMT, NIIT, self-employment tax and state tax are not included."
        )

        AccentButton(
            text = "Calculate estimate",
            onClick = onCalculate,
            leadingIcon = Icons.Outlined.Calculate,
            modifier = Modifier.fillMaxWidth()
        )
    }
}

@Composable
private fun EstimateResultContent(
    inputs: EstimateInputs,
    result: EstimateResult,
    onEdit: () -> Unit,
    onDone: () -> Unit,
    modifier: Modifier = Modifier
) {
    Column(
        modifier = modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 20.dp)
            .padding(top = 8.dp, bottom = 28.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        if (inputs.clientName.isNotBlank()) {
            Text(
                text = "Prepared for ${inputs.clientName}",
                style = MaterialTheme.typography.titleMedium,
                color = MaterialTheme.colorScheme.primary
            )
        }

        AppCard(
            containerColor = MaterialTheme.colorScheme.primaryContainer,
            contentColor = MaterialTheme.colorScheme.onPrimaryContainer,
            padding = 22.dp
        ) {
            StatusPill(
                text = "ESTIMATED FEDERAL TAX",
                containerColor = MaterialTheme.colorScheme.background.copy(alpha = 0.18f),
                contentColor = MaterialTheme.colorScheme.onPrimaryContainer
            )
            Spacer(Modifier.height(12.dp))
            Text(
                text = formatCents(result.totalTaxCents),
                style = MaterialTheme.typography.displaySmall,
                color = MaterialTheme.colorScheme.onPrimaryContainer
            )
            Spacer(Modifier.height(4.dp))
            Text(
                text = "Tax year 2025 · ${result.filingStatus.label}",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onPrimaryContainer.copy(alpha = 0.9f)
            )
        }

        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            StatCard(
                modifier = Modifier.weight(1f),
                label = "Effective rate",
                value = if (result.agiCents > 0) formatPercent(result.effectiveRatePercent) else "—"
            )
            StatCard(
                modifier = Modifier.weight(1f),
                label = "Top bracket",
                value = if (result.taxableIncomeCents > 0) "${result.marginalRatePercent}%" else "—"
            )
        }

        AppCard(padding = 18.dp) {
            Text(text = "Breakdown", style = MaterialTheme.typography.titleMedium)
            Spacer(Modifier.height(6.dp))
            InfoRow("Total income (AGI)", formatCents(result.agiCents))
            InfoRow("Standard deduction", "-" + formatCents(result.standardDeductionCents))
            InfoRow(
                label = "Taxable income",
                value = formatCents(result.taxableIncomeCents),
                emphasize = true
            )
            if (result.qualifiedDividendsCents > 0L) {
                InfoRow("Qualified dividends", formatCents(result.qualifiedDividendsCents))
            }
            if (result.preferentialGainCents > 0L) {
                InfoRow("Net long-term gain", formatCents(result.preferentialGainCents))
            }
            HorizontalDivider(
                modifier = Modifier.padding(vertical = 8.dp),
                color = MaterialTheme.colorScheme.outlineVariant
            )
            InfoRow(
                label = "Federal tax before credits",
                value = formatCents(result.totalTaxCents),
                emphasize = true
            )
        }

        AppCard(padding = 18.dp) {
            Text(text = "Notes", style = MaterialTheme.typography.titleMedium)
            Spacer(Modifier.height(8.dp))
            ResultNote(
                if (result.usedTaxTable) {
                    "Used the exact 2025 IRS tax table because taxable income is below \$100,000."
                } else {
                    "Used the 2025 rate schedule because taxable income is \$100,000 or more."
                }
            )
            ResultNote("Standard deduction only. Credits and other taxes are not included.")
            if (result.capitalLossLimited) {
                ResultNote("Capital loss is limited to \$3,000 (\$1,500 if married filing separately). Carryforward is not tracked in this estimate.")
            }
            ResultNote("Estimate only. Review before filing. This is an Android debug build.")
        }

        AccentButton(
            text = "Edit inputs",
            onClick = onEdit,
            modifier = Modifier.fillMaxWidth()
        )
        SecondaryButton(
            text = "Done",
            onClick = onDone,
            modifier = Modifier.fillMaxWidth()
        )
    }
}

@Composable
private fun StatCard(
    label: String,
    value: String,
    modifier: Modifier = Modifier
) {
    AppCard(modifier = modifier, padding = 16.dp) {
        Text(
            text = label,
            style = MaterialTheme.typography.labelMedium,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )
        Spacer(Modifier.height(4.dp))
        Text(
            text = value,
            style = MaterialTheme.typography.headlineSmall,
            fontWeight = FontWeight.SemiBold
        )
    }
}

@Composable
private fun ResultNote(text: String) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .padding(vertical = 4.dp),
        verticalAlignment = Alignment.Top
    ) {
        Icon(
            imageVector = Icons.Outlined.Info,
            contentDescription = null,
            tint = MaterialTheme.colorScheme.onSurfaceVariant,
            modifier = Modifier
                .padding(top = 1.dp)
                .size(17.dp)
        )
        Spacer(Modifier.width(8.dp))
        Text(
            text = text,
            style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            modifier = Modifier.weight(1f)
        )
    }
}
