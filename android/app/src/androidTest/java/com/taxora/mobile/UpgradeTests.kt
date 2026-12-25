package com.taxora.mobile

import android.os.Build
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.taxora.mobile.data.Client
import com.taxora.mobile.data.ClientStore
import com.taxora.mobile.tax.FilingStatus
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

private const val UPGRADE_CLIENT_ID = "upgrade-test-client"

/** Run on the old APK before the in-place update. Writes one client to the app's real storage. */
@RunWith(AndroidJUnit4::class)
class UpgradeSeedTest {
    @Test
    fun seedClientForUpgrade() {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val store = ClientStore(context)
        val others = store.loadClients().filterNot { it.id == UPGRADE_CLIENT_ID }
        store.saveClients(
            others + Client(
                id = UPGRADE_CLIENT_ID,
                name = "Upgrade Client",
                filingStatus = FilingStatus.MARRIED_JOINT,
                state = "GA",
                createdAt = 1767225600000L
            )
        )
        assertTrue(store.loadClients().any { it.id == UPGRADE_CLIENT_ID })
    }
}

/** Run on the new APK after `adb install -r`. Checks the new version and that the old client is still there. */
@RunWith(AndroidJUnit4::class)
class UpgradeVerifyTest {
    @Test
    fun clientSurvivesInPlaceUpdate() {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val info = context.packageManager.getPackageInfo(context.packageName, 0)
        val versionCode = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
            info.longVersionCode
        } else {
            @Suppress("DEPRECATION")
            info.versionCode.toLong()
        }
        assertEquals(10010L, versionCode)

        val store = ClientStore(context)
        val seeded = requireNotNull(store.loadClients().firstOrNull { it.id == UPGRADE_CLIENT_ID }) {
            "The client seeded before the update is missing after the update."
        }
        assertEquals("Upgrade Client", seeded.name)
        assertEquals(FilingStatus.MARRIED_JOINT, seeded.filingStatus)
        assertEquals("GA", seeded.state)
        assertEquals(1767225600000L, seeded.createdAt)
    }
}
