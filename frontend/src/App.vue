<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import * as api from './api'
import IncidentDetail from './IncidentDetail.vue'

const REFRESH_MS = 2000
const TEST_ERRORS = [
  { name: 'division', label: 'Division by zero' },
  { name: 'missing-key', label: 'Missing key' },
  { name: 'timeout', label: 'Service timeout' },
]

const incidents = ref([])
const config = ref(null)
const selectedId = ref(null)
const busy = ref(false)
const loaded = ref(false)
const actionError = ref('')
const connectionError = ref('')
let timer

const selected = computed(() => incidents.value.find(({ id }) => id === selectedId.value))
const statusLabel = (status) => status.replaceAll('_', ' ')

async function refresh() {
  try {
    config.value ??= await api.getConfig()
    incidents.value = await api.listIncidents()
    loaded.value = true
    connectionError.value = ''
  } catch (error) {
    connectionError.value = `Could not load the incidents: ${error.message}`
  }
}

// Wait for one refresh to finish before planning the next one
async function poll() {
  await refresh()
  timer = setTimeout(poll, REFRESH_MS)
}

async function run(action) {
  busy.value = true
  actionError.value = ''
  try {
    await action()
  } catch (error) {
    actionError.value = error.message
  }
  await refresh()
  busy.value = false
}

const createError = (name) =>
  run(async () => {
    selectedId.value = await api.triggerError(name)
  })

onMounted(poll)
onUnmounted(() => clearTimeout(timer))
</script>

<template>
  <main>
    <header>
      <h1>Autonomous Incident Resolution</h1>
      <p v-if="config" class="muted">
        Analyzer: {{ config.analyzer }} · GitHub: {{ config.github_repository ?? 'not connected' }}
      </p>
    </header>

    <section class="actions" aria-label="Create a test error">
      <span>Create a test error:</span>
      <button v-for="{ name, label } in TEST_ERRORS" :key="name" :disabled="busy" @click="createError(name)">
        {{ label }}
      </button>
    </section>

    <p v-if="connectionError" class="notice error" role="alert">{{ connectionError }}</p>
    <p v-if="actionError" class="notice error" role="alert">{{ actionError }}</p>

    <div class="layout">
      <nav aria-label="Incidents">
        <p v-if="loaded && !incidents.length" class="muted">No incidents. Create a test error to start.</p>
        <button
          v-for="incident in incidents"
          :key="incident.id"
          class="incident"
          :aria-current="incident.id === selectedId"
          @click="selectedId = incident.id"
        >
          <strong>{{ incident.title }}</strong>
          <span>
            <span class="status" :data-status="incident.status">{{ statusLabel(incident.status) }}</span>
            {{ incident.occurrences }}×
          </span>
        </button>
      </nav>

      <IncidentDetail
        v-if="selected"
        :key="selected.id"
        :incident="selected"
        :github-repository="config?.github_repository"
        :busy="busy"
        @analyze="run(() => api.analyze(selected.id))"
        @decide="(approved) => run(() => api.decide(selected.id, approved))"
        @resolve="run(() => api.resolve(selected.id))"
      />
      <p v-else-if="incidents.length" class="muted">Select an incident.</p>
    </div>
  </main>
</template>
