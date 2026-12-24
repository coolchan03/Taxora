package com.taxora.mobile

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import com.taxora.mobile.data.ClientStore
import com.taxora.mobile.ui.TaxoraApp
import com.taxora.mobile.ui.theme.TaxoraTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            val store = remember { ClientStore(applicationContext) }
            var themeMode by remember { mutableStateOf(store.loadThemeMode()) }
            val darkTheme = when (themeMode) {
                "light" -> false
                "dark" -> true
                else -> isSystemInDarkTheme()
            }
            TaxoraTheme(darkTheme = darkTheme) {
                TaxoraApp(
                    store = store,
                    themeMode = themeMode,
                    onThemeModeChange = { mode ->
                        themeMode = mode
                        store.saveThemeMode(mode)
                    }
                )
            }
        }
    }
}
