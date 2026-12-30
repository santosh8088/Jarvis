package com.santosh.jarvis.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.weight
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

@Composable
fun ChatScreen(viewModel: ChatViewModel) {
    var input by remember { mutableStateOf("") }
    val sending by viewModel.isSending
    val status by viewModel.connectionMessage
    MaterialTheme {
        Surface(Modifier.fillMaxSize(), color = Color(0xFF0B1020)) {
            Column(Modifier.fillMaxSize().padding(16.dp)) {
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically) {
                    Column {
                        Text("JARVIS", color = Color.White, fontSize = 26.sp)
                        Text("PERSONAL AI", color = Color(0xFF8EA4C8), fontSize = 11.sp)
                    }
                    TextButton(onClick = viewModel::checkConnection) { Text("Reconnect") }
                }
                Text(status, color = Color(0xFF8EA4C8), fontSize = 12.sp,
                    modifier = Modifier.padding(vertical = 10.dp))
                LazyColumn(Modifier.weight(1f).fillMaxWidth(),
                    verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    if (viewModel.messages.isEmpty()) item {
                        Text("Hello. I'm JARVIS. Connect your Windows runtime and ask me anything.",
                            color = Color(0xFFB8C7E0), modifier = Modifier.padding(top = 28.dp))
                    }
                    items(viewModel.messages) { message ->
                        Row(Modifier.fillMaxWidth(),
                            horizontalArrangement = if (message.fromUser) Arrangement.End else Arrangement.Start) {
                            Text(message.text, color = Color.White,
                                modifier = Modifier.fillMaxWidth(0.88f)
                                    .background(if (message.fromUser) Color(0xFF234B85) else Color(0xFF19243A),
                                        RoundedCornerShape(16.dp)).padding(13.dp))
                        }
                    }
                }
                if (sending) Row(verticalAlignment = Alignment.CenterVertically) {
                    CircularProgressIndicator(Modifier.padding(8.dp), color = Color(0xFF67B7FF))
                    Text("JARVIS is thinking…", color = Color(0xFF8EA4C8))
                }
                Row(Modifier.fillMaxWidth().background(Color(0xFF172238), RoundedCornerShape(18.dp)).padding(8.dp),
                    verticalAlignment = Alignment.CenterVertically) {
                    BasicTextField(value = input, onValueChange = { input = it },
                        modifier = Modifier.weight(1f).padding(10.dp),
                        textStyle = androidx.compose.ui.text.TextStyle(color = Color.White, fontSize = 15.sp),
                        decorationBox = { inner ->
                            if (input.isEmpty()) Text("Message JARVIS…", color = Color(0xFF7889A5))
                            inner()
                        }, enabled = !sending)
                    Button(onClick = { viewModel.send(input); input = "" },
                        enabled = input.isNotBlank() && !sending) { Text("Send") }
                }
                Text("Local development build • Actions are disabled", color = Color(0xFF667894),
                    fontSize = 10.sp, modifier = Modifier.align(Alignment.CenterHorizontally).padding(top = 8.dp))
            }
        }
    }
}
