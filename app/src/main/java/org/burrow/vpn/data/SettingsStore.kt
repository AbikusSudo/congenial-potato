package org.burrow.vpn.data

import android.content.Context
import androidx.datastore.preferences.core.*
import androidx.datastore.preferences.preferencesDataStore
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map

private val Context.dataStore by preferencesDataStore(name = "settings")

class SettingsStore(private val context: Context) {

    companion object {
        private val PORT = intPreferencesKey("port")
        private val WORKERS = intPreferencesKey("workers")
    }

    val portFlow: Flow<Int> = context.dataStore.data
        .map { preferences -> preferences[PORT] ?: 9000 }

    val workersFlow: Flow<Int> = context.dataStore.data
        .map { preferences -> preferences[WORKERS] ?: 4 }

    suspend fun savePort(port: Int) {
        context.dataStore.edit { preferences ->
            preferences[PORT] = port
        }
    }

    suspend fun saveWorkers(workers: Int) {
        context.dataStore.edit { preferences ->
            preferences[WORKERS] = workers
        }
    }
}