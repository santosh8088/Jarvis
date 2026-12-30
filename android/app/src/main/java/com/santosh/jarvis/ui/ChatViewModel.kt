package com.santosh.jarvis.ui

import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.santosh.jarvis.BuildConfig
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import java.util.UUID
import java.util.concurrent.TimeUnit

data class ChatMessage(val text: String, val fromUser: Boolean)

class ChatViewModel : ViewModel() {
    private val client = OkHttpClient.Builder()
        .connectTimeout(10, TimeUnit.SECONDS).readTimeout(100, TimeUnit.SECONDS).build()
    private val conversationId = UUID.randomUUID().toString()
    val messages = mutableStateListOf<ChatMessage>()
    val isSending = mutableStateOf(false)
    val connectionMessage = mutableStateOf("Connecting to local JARVIS…")

    init { checkConnection() }

    fun checkConnection() {
        viewModelScope.launch {
            connectionMessage.value = withContext(Dispatchers.IO) {
                runCatching {
                    val request = Request.Builder().url(BuildConfig.API_BASE_URL + "api/v1/status").get().build()
                    client.newCall(request).execute().use { response ->
                        if (!response.isSuccessful) error("API returned ${response.code}")
                        val json = JSONObject(response.body?.string().orEmpty())
                        if (json.optBoolean("model_available"))
                            "Local model ready: ${json.optString("model")}"
                        else "API connected; install/start ${json.optString("model")} in Ollama"
                    }
                }.getOrElse { "Backend unavailable: ${it.message ?: "check connection"}" }
            }
        }
    }

    fun send(text: String) {
        val clean = text.trim()
        if (clean.isEmpty() || isSending.value) return
        messages.add(ChatMessage(clean, true))
        isSending.value = true
        viewModelScope.launch {
            val result = withContext(Dispatchers.IO) {
                runCatching {
                    val payload = JSONObject().put("message", clean).put("conversation_id", conversationId)
                    val body = payload.toString().toRequestBody("application/json".toMediaType())
                    val request = Request.Builder().url(BuildConfig.API_BASE_URL + "api/v1/chat")
                        .post(body).build()
                    client.newCall(request).execute().use { response ->
                        val raw = response.body?.string().orEmpty()
                        val json = runCatching { JSONObject(raw) }.getOrNull()
                        if (!response.isSuccessful)
                            error(json?.optString("detail")?.takeIf { it.isNotBlank() } ?: "Request failed: ${response.code}")
                        json?.optString("reply")?.takeIf { it.isNotBlank() } ?: error("Empty reply")
                    }
                }
            }
            result.onSuccess { messages.add(ChatMessage(it, false)) }
                .onFailure { messages.add(ChatMessage("Local AI error: ${it.message}", false)) }
            isSending.value = false
        }
    }
}
