package com.mediaflow.universal.ui.settings

import android.app.Application
import android.content.Intent
import android.net.Uri
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.mediaflow.universal.BuildConfig
import com.mediaflow.universal.data.DefaultFormat
import com.mediaflow.universal.data.DefaultQuality
import com.mediaflow.universal.data.DownloadLocation
import com.mediaflow.universal.data.ThemeMode
import com.mediaflow.universal.data.UserPreferences
import com.mediaflow.universal.download.DownloadCoordinator
import com.mediaflow.universal.update.UpdateChecker
import com.mediaflow.universal.update.UpdateResult
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch

/** UI state for the manual "check for updates" action. */
sealed interface UpdateUiState {
    data object Idle : UpdateUiState
    data object Checking : UpdateUiState
    data object UpToDate : UpdateUiState
    data class Available(
        val version: String,
        val downloadUrl: String,
        val releaseUrl: String
    ) : UpdateUiState

    data object Failed : UpdateUiState
}

class SettingsViewModel(application: Application) : AndroidViewModel(application) {
    private val preferences = UserPreferences(application)
    private val coordinator = DownloadCoordinator(application)

    val prefs = preferences.flow.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), null)

    private val _update = MutableStateFlow<UpdateUiState>(UpdateUiState.Idle)
    val update: StateFlow<UpdateUiState> = _update.asStateFlow()

    init {
        // Check quietly on first open so the user is told about a newer release automatically.
        checkForUpdates()
    }

    fun setTheme(value: ThemeMode) = viewModelScope.launch { preferences.setTheme(value) }
    fun setFormat(value: DefaultFormat) = viewModelScope.launch { preferences.setFormat(value) }
    fun setQuality(value: DefaultQuality) = viewModelScope.launch { preferences.setQuality(value) }
    fun setLocation(value: DownloadLocation) = viewModelScope.launch { preferences.setLocation(value) }
    fun setWifiOnly(value: Boolean) = viewModelScope.launch { preferences.setWifiOnly(value) }
    fun clearHistory() = viewModelScope.launch { coordinator.clearHistory() }

    fun checkForUpdates() {
        if (_update.value is UpdateUiState.Checking) return
        viewModelScope.launch {
            _update.value = UpdateUiState.Checking
            _update.value = when (val result = UpdateChecker.check(BuildConfig.VERSION_NAME)) {
                UpdateResult.UpToDate -> UpdateUiState.UpToDate
                is UpdateResult.Available -> UpdateUiState.Available(
                    version = result.version,
                    downloadUrl = result.downloadUrl,
                    releaseUrl = result.releaseUrl
                )
                UpdateResult.Failed -> UpdateUiState.Failed
            }
        }
    }

    fun dismissUpdate() {
        _update.value = UpdateUiState.Idle
    }

    /** Opens the release/download page in the browser. The user installs the APK manually. */
    fun openUrl(url: String) {
        val context = getApplication<Application>()
        runCatching {
            context.startActivity(
                Intent(Intent.ACTION_VIEW, Uri.parse(url))
                    .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            )
        }
    }
}
