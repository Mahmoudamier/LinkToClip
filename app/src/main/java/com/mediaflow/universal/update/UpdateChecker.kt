package com.mediaflow.universal.update

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.OkHttpClient
import okhttp3.Request
import org.json.JSONObject
import java.util.concurrent.TimeUnit

/** Result of asking GitHub whether a newer public release exists. */
sealed interface UpdateResult {
    data object UpToDate : UpdateResult
    data class Available(
        val version: String,
        val downloadUrl: String,
        val releaseUrl: String
    ) : UpdateResult

    data object Failed : UpdateResult
}

/**
 * Reads the latest public release from the GitHub Releases API. It never downloads or installs
 * anything by itself: it only reports whether a newer version exists and where to get it.
 */
object UpdateChecker {

    private const val REPO = "Mahmoudamier/LinkToClip"
    private const val LATEST_RELEASE_API = "https://api.github.com/repos/$REPO/releases/latest"
    private const val FALLBACK_APK_URL =
        "https://github.com/$REPO/releases/latest/download/LinkToClip.apk"
    private const val RELEASES_PAGE = "https://github.com/$REPO/releases"

    private val client = OkHttpClient.Builder()
        .connectTimeout(15, TimeUnit.SECONDS)
        .readTimeout(15, TimeUnit.SECONDS)
        .build()

    suspend fun check(currentVersion: String): UpdateResult = withContext(Dispatchers.IO) {
        try {
            val request = Request.Builder()
                .url(LATEST_RELEASE_API)
                .header("Accept", "application/vnd.github+json")
                .header("User-Agent", "LinkToClip")
                .build()

            client.newCall(request).execute().use { response ->
                if (!response.isSuccessful) return@withContext UpdateResult.Failed
                val body = response.body?.string() ?: return@withContext UpdateResult.Failed
                val json = JSONObject(body)
                val tag = json.optString("tag_name").trim()
                if (tag.isBlank()) return@withContext UpdateResult.Failed

                val releaseUrl = json.optString("html_url").ifBlank { RELEASES_PAGE }
                val apkUrl = findApkAsset(json) ?: FALLBACK_APK_URL

                if (isNewer(tag, currentVersion)) {
                    UpdateResult.Available(
                        version = normaliseVersion(tag),
                        downloadUrl = apkUrl,
                        releaseUrl = releaseUrl
                    )
                } else {
                    UpdateResult.UpToDate
                }
            }
        } catch (e: Exception) {
            UpdateResult.Failed
        }
    }

    private fun findApkAsset(json: JSONObject): String? {
        val assets = json.optJSONArray("assets") ?: return null
        for (i in 0 until assets.length()) {
            val asset = assets.optJSONObject(i) ?: continue
            if (asset.optString("name").endsWith(".apk", ignoreCase = true)) {
                val url = asset.optString("browser_download_url")
                if (url.isNotBlank()) return url
            }
        }
        return null
    }

    /** True when [latest] is a strictly greater semantic version than [current]. */
    fun isNewer(latest: String, current: String): Boolean {
        val a = versionParts(latest)
        val b = versionParts(current)
        for (i in 0 until maxOf(a.size, b.size)) {
            val x = a.getOrElse(i) { 0 }
            val y = b.getOrElse(i) { 0 }
            if (x != y) return x > y
        }
        return false
    }

    private fun normaliseVersion(tag: String): String = tag.trim().trimStart('v', 'V').ifBlank { tag }

    private fun versionParts(version: String): List<Int> =
        normaliseVersion(version)
            .substringBefore('-')
            .substringBefore('+')
            .split('.')
            .map { part -> part.takeWhile { it.isDigit() }.toIntOrNull() ?: 0 }
}
