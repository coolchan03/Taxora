package com.taxora.mobile.ui

import androidx.compose.foundation.BorderStroke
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
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Add
import androidx.compose.material.icons.outlined.Calculate
import androidx.compose.material.icons.outlined.ChevronRight
import androidx.compose.material.icons.outlined.Delete
import androidx.compose.material.icons.outlined.People
import androidx.compose.material.icons.outlined.Search
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.taxora.mobile.data.Client
import com.taxora.mobile.tax.FilingStatus
import java.text.DateFormat
import java.util.Date

@Composable
fun ClientAvatar(
    name: String,
    size: Int = 44,
    modifier: Modifier = Modifier
) {
    val initials = name.trim()
        .split(Regex("\\s+"))
        .filter { it.isNotBlank() }
        .take(2)
        .joinToString("") { it.first().uppercase() }
        .ifBlank { "?" }
    Surface(
        modifier = modifier.size(size.dp),
        shape = CircleShape,
        color = MaterialTheme.colorScheme.primaryContainer,
        contentColor = MaterialTheme.colorScheme.onPrimaryContainer
    ) {
        Column(
            modifier = Modifier.fillMaxSize(),
            verticalArrangement = Arrangement.Center,
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Text(
                text = initials,
                style = MaterialTheme.typography.titleSmall,
                fontWeight = FontWeight.Bold
            )
        }
    }
}

@Composable
fun ClientsScreen(
    clients: List<Client>,
    query: String,
    onQueryChange: (String) -> Unit,
    onAddClient: () -> Unit,
    onOpenClient: (Client) -> Unit
) {
    val filtered = clients.filter { client ->
        query.isBlank() ||
            client.name.contains(query.trim(), ignoreCase = true) ||
            client.state.contains(query.trim(), ignoreCase = true) ||
            client.filingStatus.label.contains(query.trim(), ignoreCase = true) ||
            client.filingStatus.shortLabel.contains(query.trim(), ignoreCase = true)
    }
    LazyColumn(
        modifier = Modifier.fillMaxSize(),
        contentPadding = androidx.compose.foundation.layout.PaddingValues(
            start = 20.dp,
            end = 20.dp,
            top = 8.dp,
            bottom = 28.dp
        ),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        item {
            Column {
                Text(
                    text = "Clients",
                    style = MaterialTheme.typography.headlineMedium,
                    color = MaterialTheme.colorScheme.onBackground
                )
                Spacer(Modifier.height(2.dp))
                Text(
                    text = if (clients.isEmpty()) {
                        "No clients on this device"
                    } else {
                        "${clients.size} client${if (clients.size == 1) "" else "s"} on this device"
                    },
                    style = MaterialTheme.typography.bodyMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
            }
        }
        item {
            OutlinedTextField(
                value = query,
                onValueChange = onQueryChange,
                modifier = Modifier.fillMaxWidth(),
                placeholder = { Text("Search clients") },
                leadingIcon = {
                    Icon(
                        imageVector = Icons.Outlined.Search,
                        contentDescription = null
                    )
                },
                singleLine = true,
                shape = RoundedCornerShape(12.dp),
                colors = OutlinedTextFieldDefaults.colors(
                    focusedBorderColor = MaterialTheme.colorScheme.primary,
                    unfocusedBorderColor = MaterialTheme.colorScheme.outline,
                    cursorColor = MaterialTheme.colorScheme.primary
                )
            )
        }
        item {
            AccentButton(
                text = "Add client",
                onClick = onAddClient,
                leadingIcon = Icons.Outlined.Add,
                modifier = Modifier.fillMaxWidth()
            )
        }
        if (clients.isEmpty()) {
            item {
                AppCard(padding = 12.dp) {
                    EmptyState(
                        icon = Icons.Outlined.People,
                        title = "No clients yet",
                        body = "Add a client to save a name, filing status and state on this phone.",
                        actionText = "Add your first client",
                        onAction = onAddClient
                    )
                }
            }
        } else if (filtered.isEmpty()) {
            item {
                AppCard(padding = 12.dp) {
                    EmptyState(
                        icon = Icons.Outlined.Search,
                        title = "No matching clients",
                        body = "Try another name, state or filing status."
                    )
                }
            }
        } else {
            items(filtered, key = { it.id }) { client ->
                AppCard(
                    onClick = { onOpenClient(client) },
                    padding = 14.dp
                ) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        ClientAvatar(name = client.name, size = 44)
                        Spacer(Modifier.width(12.dp))
                        Column(modifier = Modifier.weight(1f)) {
                            Text(
                                text = client.name,
                                style = MaterialTheme.typography.titleMedium,
                                maxLines = 1
                            )
                            Spacer(Modifier.height(3.dp))
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                StatusPill(text = client.filingStatus.shortLabel)
                                if (client.state.isNotBlank()) {
                                    Spacer(Modifier.width(8.dp))
                                    StatusPill(
                                        text = client.state,
                                        containerColor = MaterialTheme.colorScheme.surfaceVariant,
                                        contentColor = MaterialTheme.colorScheme.onSurfaceVariant
                                    )
                                }
                            }
                        }
                        Spacer(Modifier.width(8.dp))
                        Icon(
                            imageVector = Icons.Outlined.ChevronRight,
                            contentDescription = null,
                            tint = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                }
            }
        }
    }
}

@Composable
fun AddClientScreen(
    onSave: (name: String, status: FilingStatus, state: String) -> Unit,
    onBack: () -> Unit
) {
    var name by remember { mutableStateOf("") }
    var state by remember { mutableStateOf("") }
    var status by remember { mutableStateOf(FilingStatus.SINGLE) }
    var nameError by remember { mutableStateOf<String?>(null) }
    var stateError by remember { mutableStateOf<String?>(null) }

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TaxoraTopBar(
                title = "New client",
                subtitle = "Saved on this device",
                onBack = onBack
            )
        }
    ) { innerPadding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(innerPadding)
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 20.dp)
                .padding(top = 8.dp, bottom = 28.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            OutlinedTextField(
                value = name,
                onValueChange = {
                    name = it
                    if (nameError != null) nameError = null
                },
                modifier = Modifier.fillMaxWidth(),
                label = { Text("Client name") },
                singleLine = true,
                isError = nameError != null,
                supportingText = if (nameError != null) {
                    { Text(nameError!!) }
                } else {
                    null
                },
                shape = RoundedCornerShape(12.dp),
                colors = OutlinedTextFieldDefaults.colors(
                    focusedBorderColor = MaterialTheme.colorScheme.primary,
                    unfocusedBorderColor = MaterialTheme.colorScheme.outline,
                    cursorColor = MaterialTheme.colorScheme.primary
                )
            )
            OutlinedTextField(
                value = state,
                onValueChange = { raw ->
                    state = raw.filter { it.isLetter() }.take(2).uppercase()
                    if (stateError != null) stateError = null
                },
                modifier = Modifier.fillMaxWidth(),
                label = { Text("State code (optional)") },
                placeholder = { Text("e.g. GA") },
                singleLine = true,
                isError = stateError != null,
                supportingText = if (stateError != null) {
                    { Text(stateError!!) }
                } else {
                    { Text("Two letters, such as GA or NY.") }
                },
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Text),
                shape = RoundedCornerShape(12.dp),
                colors = OutlinedTextFieldDefaults.colors(
                    focusedBorderColor = MaterialTheme.colorScheme.primary,
                    unfocusedBorderColor = MaterialTheme.colorScheme.outline,
                    cursorColor = MaterialTheme.colorScheme.primary
                )
            )
            Column {
                Text(
                    text = "Filing status",
                    style = MaterialTheme.typography.titleMedium
                )
                Spacer(Modifier.height(8.dp))
                FilingStatusSelector(selected = status, onSelect = { status = it })
            }
            NoticeCard(
                text = "Keep this list simple. Do not store Social Security numbers, bank details or tax documents in the client record."
            )
            AccentButton(
                text = "Save client",
                onClick = {
                    val trimmedName = name.trim()
                    val trimmedState = state.trim().uppercase()
                    nameError = if (trimmedName.isBlank()) "Enter a client name." else null
                    stateError = if (trimmedState.isNotEmpty() && !trimmedState.matches(Regex("[A-Z]{2}"))) {
                        "Use a two-letter state code."
                    } else {
                        null
                    }
                    if (nameError == null && stateError == null) {
                        onSave(trimmedName, status, trimmedState)
                    }
                },
                modifier = Modifier.fillMaxWidth()
            )
        }
    }
}

@Composable
fun ClientDetailScreen(
    client: Client,
    onStartEstimate: () -> Unit,
    onDelete: () -> Unit,
    onBack: () -> Unit
) {
    var showDeleteDialog by remember { mutableStateOf(false) }
    val createdDate = remember(client.createdAt) {
        if (client.createdAt > 0L) {
            DateFormat.getDateInstance(DateFormat.MEDIUM).format(Date(client.createdAt))
        } else {
            "Unknown"
        }
    }

    if (showDeleteDialog) {
        AlertDialog(
            onDismissRequest = { showDeleteDialog = false },
            title = { Text("Delete ${client.name}?") },
            text = { Text("This removes the client from this device. Calculator inputs are not saved as a client record.") },
            confirmButton = {
                TextButton(
                    onClick = {
                        showDeleteDialog = false
                        onDelete()
                    },
                    colors = ButtonDefaults.textButtonColors(
                        contentColor = MaterialTheme.colorScheme.error
                    )
                ) {
                    Text("Delete")
                }
            },
            dismissButton = {
                TextButton(onClick = { showDeleteDialog = false }) {
                    Text("Cancel")
                }
            }
        )
    }

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TaxoraTopBar(
                title = "Client",
                subtitle = client.filingStatus.label,
                onBack = onBack
            )
        }
    ) { innerPadding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(innerPadding)
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 20.dp)
                .padding(top = 8.dp, bottom = 28.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            AppCard(padding = 20.dp) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    ClientAvatar(name = client.name, size = 56)
                    Spacer(Modifier.width(14.dp))
                    Column(modifier = Modifier.weight(1f)) {
                        Text(
                            text = client.name,
                            style = MaterialTheme.typography.headlineSmall
                        )
                        Spacer(Modifier.height(4.dp))
                        Text(
                            text = "Created $createdDate",
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                }
                Spacer(Modifier.height(16.dp))
                InfoRow("Filing status", client.filingStatus.label)
                InfoRow("State", client.state.ifBlank { "Not set" })
                InfoRow("Tax year", "2025")
            }

            AccentButton(
                text = "Start estimate",
                onClick = onStartEstimate,
                leadingIcon = Icons.Outlined.Calculate,
                modifier = Modifier.fillMaxWidth()
            )
            SecondaryButton(
                text = "Delete client",
                onClick = { showDeleteDialog = true },
                leadingIcon = Icons.Outlined.Delete,
                contentColor = MaterialTheme.colorScheme.error,
                modifier = Modifier.fillMaxWidth()
            )
            NoticeCard(text = "Estimates are not saved automatically. The calculator keeps the last inputs while the app stays open.")
        }
    }
}
