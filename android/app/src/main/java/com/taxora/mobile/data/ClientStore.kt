package com.taxora.mobile.data

import android.content.Context
import com.taxora.mobile.tax.FilingStatus
import org.json.JSONArray
import org.json.JSONException
import org.json.JSONObject
import java.util.UUID

data class Client(
    val id: String,
    val name: String,
    val filingStatus: FilingStatus,
    val state: String,
    val createdAt: Long
)

/** Small local store: clients and appearance preference stay on this device. */
class ClientStore(context: Context) {
    private val prefs = context.getSharedPreferences("taxora_prefs", Context.MODE_PRIVATE)

    fun newId(): String = UUID.randomUUID().toString()

    fun loadClients(): List<Client> {
        val raw = prefs.getString("clients", null) ?: return emptyList()
        return try {
            val array = JSONArray(raw)
            buildList {
                for (i in 0 until array.length()) {
                    val item = array.optJSONObject(i) ?: continue
                    val id = item.optString("id")
                    val name = item.optString("name").trim()
                    if (id.isBlank() || name.isBlank()) continue
                    val status = runCatching {
                        FilingStatus.valueOf(item.optString("filingStatus", FilingStatus.SINGLE.name))
                    }.getOrDefault(FilingStatus.SINGLE)
                    add(
                        Client(
                            id = id,
                            name = name,
                            filingStatus = status,
                            state = item.optString("state", ""),
                            createdAt = item.optLong("createdAt", 0L)
                        )
                    )
                }
            }
        } catch (_: JSONException) {
            emptyList()
        }
    }

    fun saveClients(clients: List<Client>) {
        val array = JSONArray()
        for (client in clients) {
            val item = JSONObject()
            item.put("id", client.id)
            item.put("name", client.name)
            item.put("filingStatus", client.filingStatus.name)
            item.put("state", client.state)
            item.put("createdAt", client.createdAt)
            array.put(item)
        }
        // commit() so a client saved just before the app is killed (or updated) is on disk.
        prefs.edit().putString("clients", array.toString()).commit()
    }

    fun loadThemeMode(): String = prefs.getString("theme_mode", "system") ?: "system"

    fun saveThemeMode(mode: String) {
        prefs.edit().putString("theme_mode", mode).apply()
    }
}
