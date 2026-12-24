package com.taxora.mobile.ui

import android.content.Context
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onFirst
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.onRoot
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performTextInput
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.github.takahirom.roborazzi.captureRoboImage
import com.taxora.mobile.data.Client
import com.taxora.mobile.data.ClientStore
import com.taxora.mobile.tax.FilingStatus
import com.taxora.mobile.ui.theme.TaxoraTheme
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/**
 * Drives the real Compose UI on the JVM with Robolectric and saves PNGs with
 * Roborazzi. The screenshots are visual evidence for review; the assertions
 * cover the main user flows.
 */
@RunWith(AndroidJUnit4::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [35], qualifiers = "w411dp-h914dp-normal-long-notround-any-420dpi-keyshidden-nonav")
class AppUiTest {

    @get:Rule
    val composeRule = createComposeRule()

    private lateinit var context: Context
    private lateinit var store: ClientStore

    @Before
    fun setUp() {
        context = ApplicationProvider.getApplicationContext()
        context.getSharedPreferences("taxora_prefs", Context.MODE_PRIVATE).edit().clear().commit()
        store = ClientStore(context)
    }

    private fun launch(initialThemeMode: String = "light") {
        composeRule.setContent {
            var mode by remember { mutableStateOf(initialThemeMode) }
            val darkTheme = when (mode) {
                "light" -> false
                "dark" -> true
                else -> false
            }
            TaxoraTheme(darkTheme = darkTheme) {
                TaxoraApp(
                    store = store,
                    themeMode = mode,
                    onThemeModeChange = { mode = it }
                )
            }
        }
    }

    private fun shot(name: String) {
        composeRule.waitForIdle()
        composeRule.onRoot().captureRoboImage("build/outputs/roborazzi/$name.png")
    }

    @Test
    fun homeClientEstimateFlow() {
        launch()

        composeRule.onNodeWithText("Know your tax before you file.").assertIsDisplayed()
        shot("01-home-empty")

        composeRule.onNodeWithText("Add client").performClick()
        shot("02-add-client-empty")

        composeRule.onNodeWithText("Client name").performTextInput("Jordan Avery")
        composeRule.onNodeWithText("State code (optional)").performTextInput("ga")
        composeRule.onNodeWithText("GA").assertIsDisplayed()
        shot("03-add-client-filled")

        composeRule.onNodeWithText("Save client").performScrollTo().performClick()
        composeRule.onNodeWithText("Created", substring = true).assertIsDisplayed()
        shot("04-client-detail")

        composeRule.onNodeWithText("Start estimate").performClick()
        shot("05-estimate-form-empty")

        composeRule.onNodeWithText("Wages, salaries and tips (W-2)").performTextInput("60000")
        shot("06-estimate-form-filled")

        composeRule.onNodeWithText("Calculate estimate").performScrollTo().performClick()
        shot("07-estimate-result")
        composeRule.onAllNodesWithText("\$5,075.00").onFirst().assertIsDisplayed()

        composeRule.onNodeWithText("Done").performScrollTo().performClick()
        composeRule.onNodeWithText("Jordan Avery").assertIsDisplayed()
        shot("08-home-with-client")
    }

    @Test
    fun estimateValidationShowsFieldErrors() {
        launch()

        composeRule.onNodeWithText("Start estimate").performClick()
        composeRule.onNodeWithText("Wages, salaries and tips (W-2)").performTextInput("12.345")
        composeRule.onNodeWithText("Ordinary dividends").performTextInput("100")
        composeRule.onNodeWithText("Qualified dividends (part of ordinary dividends)")
            .performTextInput("200")
        composeRule.onNodeWithText("Calculate estimate").performScrollTo().performClick()

        composeRule.onNodeWithText("Enter a dollar amount, for example 42500 or 42500.00.")
            .assertIsDisplayed()
        composeRule.onNodeWithText("Qualified dividends cannot be more than ordinary dividends.")
            .assertIsDisplayed()
        composeRule.onNodeWithText("Wages, salaries and tips (W-2)").performScrollTo()
        shot("16-estimate-errors")
    }

    @Test
    fun tabsFormsAndThemeFlow() {
        store.saveClients(
            listOf(
                Client("c1", "Jordan Avery", FilingStatus.MARRIED_JOINT, "GA", 1_767_225_600_000L),
                Client("c2", "Morgan Patel", FilingStatus.SINGLE, "NY", 1_767_312_000_000L)
            )
        )
        launch()

        composeRule.onNodeWithTag("tab-clients").performClick()
        composeRule.onNodeWithText("2 clients on this device").assertIsDisplayed()
        shot("15-clients-list")

        composeRule.onNodeWithTag("tab-forms").performClick()
        shot("09-forms-list")

        composeRule.onNodeWithTag("category-business").performClick()
        shot("10-forms-business-filter")

        composeRule.onNodeWithTag("category-all").performClick()
        composeRule.onNodeWithText("U.S. Individual Income Tax Return").performClick()
        shot("11-form-detail")
        composeRule.onNodeWithContentDescription("Back").performClick()

        composeRule.onNodeWithTag("tab-settings").performClick()
        shot("12-settings-light")

        composeRule.onNodeWithText("Dark").performClick()
        shot("13-settings-dark")

        composeRule.onNodeWithTag("tab-home").performClick()
        shot("14-home-dark")
    }
}
