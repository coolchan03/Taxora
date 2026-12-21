package com.taxora.mobile.ui

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Description
import androidx.compose.material.icons.outlined.Home
import androidx.compose.material.icons.outlined.People
import androidx.compose.material.icons.outlined.Settings
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.unit.dp
import com.taxora.mobile.data.Client
import com.taxora.mobile.data.ClientStore
import com.taxora.mobile.tax.EstimateInputs
import com.taxora.mobile.tax.EstimateOutcome
import com.taxora.mobile.tax.EstimateResult
import com.taxora.mobile.tax.FieldErrors
import com.taxora.mobile.tax.calculateEstimate

enum class AppTab(val label: String, val icon: ImageVector) {
    HOME("Home", Icons.Outlined.Home),
    CLIENTS("Clients", Icons.Outlined.People),
    FORMS("Forms", Icons.Outlined.Description),
    SETTINGS("Settings", Icons.Outlined.Settings)
}

private sealed interface Overlay {
    data object Estimate : Overlay
    data object AddClient : Overlay
    data class ClientDetail(val clientId: String) : Overlay
    data class FormDetail(val form: TaxForm) : Overlay
}

@Composable
fun TaxoraApp(
    store: ClientStore,
    themeMode: String,
    onThemeModeChange: (String) -> Unit
) {
    var activeTab by remember { mutableStateOf(AppTab.HOME) }
    var overlay by remember { mutableStateOf<Overlay?>(null) }
    var clients by remember { mutableStateOf(store.loadClients()) }
    var clientQuery by remember { mutableStateOf("") }
    var formQuery by remember { mutableStateOf("") }
    var formCategory by remember { mutableStateOf<FormCategory?>(null) }
    var estimateInputs by remember { mutableStateOf(EstimateInputs()) }
    var estimateResult by remember { mutableStateOf<EstimateResult?>(null) }
    var estimateErrors by remember { mutableStateOf(FieldErrors()) }

    fun openEstimate(client: Client?) {
        if (client != null) {
            estimateInputs = estimateInputs.copy(
                clientName = client.name,
                filingStatus = client.filingStatus
            )
        } else {
            estimateInputs = estimateInputs.copy(clientName = "")
        }
        estimateResult = null
        estimateErrors = FieldErrors()
        overlay = Overlay.Estimate
    }

    BackHandler(enabled = overlay != null) {
        if (overlay == Overlay.Estimate && estimateResult != null) {
            estimateResult = null
            estimateErrors = FieldErrors()
        } else {
            overlay = null
        }
    }

    when (val current = overlay) {
        null -> {
            Scaffold(
                containerColor = MaterialTheme.colorScheme.background,
                bottomBar = {
                    TaxoraBottomBar(
                        activeTab = activeTab,
                        onSelect = { activeTab = it }
                    )
                }
            ) { innerPadding ->
                Box(
                    modifier = Modifier
                        .fillMaxSize()
                        .padding(innerPadding)
                ) {
                    when (activeTab) {
                        AppTab.HOME -> HomeScreen(
                            clients = clients,
                            onStartEstimate = { openEstimate(null) },
                            onAddClient = { overlay = Overlay.AddClient },
                            onOpenClient = { client -> overlay = Overlay.ClientDetail(client.id) },
                            onOpenClients = { activeTab = AppTab.CLIENTS },
                            onOpenForms = { activeTab = AppTab.FORMS }
                        )
                        AppTab.CLIENTS -> ClientsScreen(
                            clients = clients,
                            query = clientQuery,
                            onQueryChange = { clientQuery = it },
                            onAddClient = { overlay = Overlay.AddClient },
                            onOpenClient = { client -> overlay = Overlay.ClientDetail(client.id) }
                        )
                        AppTab.FORMS -> FormsScreen(
                            query = formQuery,
                            onQueryChange = { formQuery = it },
                            category = formCategory,
                            onCategoryChange = { formCategory = it },
                            onOpenForm = { form -> overlay = Overlay.FormDetail(form) }
                        )
                        AppTab.SETTINGS -> SettingsScreen(
                            themeMode = themeMode,
                            onThemeModeChange = onThemeModeChange,
                            clientCount = clients.size
                        )
                    }
                }
            }
        }
        Overlay.Estimate -> EstimateScreen(
            inputs = estimateInputs,
            result = estimateResult,
            errors = estimateErrors,
            onInputsChange = {
                estimateInputs = it
                estimateErrors = FieldErrors()
            },
            onCalculate = {
                when (val outcome = calculateEstimate(estimateInputs)) {
                    is EstimateOutcome.Success -> {
                        estimateResult = outcome.result
                        estimateErrors = FieldErrors()
                    }
                    is EstimateOutcome.Invalid -> {
                        estimateErrors = outcome.errors
                        estimateResult = null
                    }
                }
            },
            onEdit = {
                estimateResult = null
                estimateErrors = FieldErrors()
            },
            onBack = { overlay = null }
        )
        Overlay.AddClient -> AddClientScreen(
            onSave = { name, status, state ->
                val client = Client(
                    id = store.newId(),
                    name = name,
                    filingStatus = status,
                    state = state,
                    createdAt = System.currentTimeMillis()
                )
                val updated = clients + client
                clients = updated
                store.saveClients(updated)
                overlay = Overlay.ClientDetail(client.id)
            },
            onBack = { overlay = null }
        )
        is Overlay.ClientDetail -> {
            val client = clients.firstOrNull { it.id == current.clientId }
            if (client == null) {
                LaunchedEffect(current.clientId) { overlay = null }
            } else {
                ClientDetailScreen(
                    client = client,
                    onStartEstimate = { openEstimate(client) },
                    onDelete = {
                        val updated = clients.filterNot { it.id == client.id }
                        clients = updated
                        store.saveClients(updated)
                        overlay = null
                    },
                    onBack = { overlay = null }
                )
            }
        }
        is Overlay.FormDetail -> FormDetailScreen(
            form = current.form,
            onBack = { overlay = null }
        )
    }
}

@Composable
private fun TaxoraBottomBar(
    activeTab: AppTab,
    onSelect: (AppTab) -> Unit
) {
    Column {
        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
        NavigationBar(
            containerColor = MaterialTheme.colorScheme.surface,
            tonalElevation = 0.dp
        ) {
            AppTab.values().forEach { tab ->
                NavigationBarItem(
                    modifier = Modifier.testTag("tab-${tab.label.lowercase()}"),
                    selected = activeTab == tab,
                    onClick = { onSelect(tab) },
                    icon = {
                        Icon(
                            imageVector = tab.icon,
                            contentDescription = null
                        )
                    },
                    label = {
                        Text(
                            text = tab.label,
                            style = MaterialTheme.typography.labelSmall
                        )
                    },
                    colors = NavigationBarItemDefaults.colors(
                        selectedIconColor = MaterialTheme.colorScheme.primary,
                        selectedTextColor = MaterialTheme.colorScheme.primary,
                        indicatorColor = MaterialTheme.colorScheme.primaryContainer,
                        unselectedIconColor = MaterialTheme.colorScheme.onSurfaceVariant,
                        unselectedTextColor = MaterialTheme.colorScheme.onSurfaceVariant
                    )
                )
            }
        }
    }
}
