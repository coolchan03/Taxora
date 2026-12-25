package com.taxora.mobile.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FilterChipDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.unit.dp

@Composable
fun SettingsScreen(
    themeMode: String,
    onThemeModeChange: (String) -> Unit,
    clientCount: Int
) {
    val uriHandler = LocalUriHandler.current
    val options = listOf(
        "system" to "System",
        "light" to "Light",
        "dark" to "Dark"
    )
    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 20.dp)
            .padding(top = 8.dp, bottom = 28.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        Column {
            Text(
                text = "Settings",
                style = MaterialTheme.typography.headlineMedium,
                color = MaterialTheme.colorScheme.onBackground
            )
            Spacer(Modifier.height(2.dp))
            Text(
                text = "Taxora Android 1.0.10-debug",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
        }

        AppCard(padding = 18.dp) {
            Text(text = "Appearance", style = MaterialTheme.typography.titleMedium)
            Spacer(Modifier.height(4.dp))
            Text(
                text = "Choose how Taxora looks on this device.",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
            Spacer(Modifier.height(10.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                options.forEach { (value, label) ->
                    FilterChip(
                        selected = themeMode == value,
                        onClick = { onThemeModeChange(value) },
                        label = { Text(label) },
                        colors = FilterChipDefaults.filterChipColors(
                            selectedContainerColor = MaterialTheme.colorScheme.primaryContainer,
                            selectedLabelColor = MaterialTheme.colorScheme.onPrimaryContainer
                        )
                    )
                }
            }
        }

        AppCard(padding = 18.dp) {
            Text(text = "Calculation", style = MaterialTheme.typography.titleMedium)
            Spacer(Modifier.height(6.dp))
            InfoRow("Tax year", "2025")
            InfoRow("Scope", "Federal individual estimate")
            InfoRow("Tax method", "IRS tax table and rate schedule")
            InfoRow("Storage", "On this device only, not encrypted")
            InfoRow("Clients saved", clientCount.toString())
            Spacer(Modifier.height(6.dp))
            Text(
                text = "The estimate follows the desktop Taxora engine for the 2025 ordinary tax and qualified dividend/capital gain worksheet. The desktop app remains the full calculation source of truth. Clients are kept only on this phone and are not encrypted: do not enter Social Security numbers or bank details, and note that uninstalling the app or an update that cannot be installed in place deletes them.",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
        }

        AppCard(padding = 18.dp) {
            Text(text = "About", style = MaterialTheme.typography.titleMedium)
            Spacer(Modifier.height(6.dp))
            InfoRow("Version", "1.0.10-debug")
            InfoRow("Build type", "Debug APK")
            Spacer(Modifier.height(6.dp))
            Text(
                text = "UI/UX guidance uses the UI/UX Pro Max skill by nicohodt: generated design system, Jetpack Compose stack rules and mobile form, touch-target and navigation checks.",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
            TextButton(
                onClick = {
                    uriHandler.openUri("https://github.com/nicohodt/claude-code-ui-ux-skill")
                },
                contentPadding = androidx.compose.foundation.layout.PaddingValues(horizontal = 0.dp, vertical = 8.dp)
            ) {
                Text("Open UI/UX Pro Max on GitHub", style = MaterialTheme.typography.labelMedium)
            }
            Spacer(Modifier.height(2.dp))
            Text(
                text = "This debug build is for testing. It does not file returns, fill official PDFs or replace the desktop app.",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
        }

        Text(
            text = "Taxora Android debug build · Not for filing",
            style = MaterialTheme.typography.labelSmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            modifier = Modifier.fillMaxWidth()
        )
    }
}
