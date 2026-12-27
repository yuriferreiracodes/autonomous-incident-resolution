<script setup>
import { computed } from 'vue'

const props = defineProps({
  incident: { type: Object, required: true },
  githubRepository: { type: String, default: null },
  busy: { type: Boolean, default: false },
})
defineEmits(['analyze', 'decide', 'resolve'])

const status = computed(() => props.incident.status)
const canAnalyze = computed(() => ['open', 'rejected', 'failed'].includes(status.value))
const canResolve = computed(
  () => !['analyzing', 'creating_issue', 'resolved'].includes(status.value),
)
</script>

<template>
  <article class="panel">
    <header>
      <h2>{{ incident.title }}</h2>
      <p>{{ incident.message }}</p>
      <p class="muted">
        Incident {{ incident.id }} · from {{ incident.source }} · seen {{ incident.occurrences }}×
      </p>
    </header>

    <p v-if="incident.error" class="notice error" role="alert">{{ incident.error }}</p>
    <p v-if="status === 'analyzing'" class="notice" role="status">The agent is working…</p>
    <p v-if="status === 'approved'" class="notice" role="status">
      <template v-if="incident.issue_url">
        Issue created:
        <a :href="incident.issue_url" target="_blank" rel="noopener">{{ incident.issue_url }}</a>
      </template>
      <template v-else>Approved. GitHub is not connected, so no issue was created.</template>
    </p>

    <section v-if="incident.analysis">
      <h3>Root cause</h3>
      <p>{{ incident.analysis.root_cause }}</p>
      <h3>Fix plan</h3>
      <ol>
        <li v-for="step in incident.analysis.fix_plan" :key="step">{{ step }}</li>
      </ol>
      <p class="muted">
        Confidence: {{ incident.analysis.confidence }} · Analyzed by {{ incident.analyzed_by }}
      </p>
      <details :open="status === 'awaiting_approval'">
        <summary>GitHub issue draft</summary>
        <pre>{{ incident.issue_draft.title }}

{{ incident.issue_draft.body }}</pre>
      </details>
    </section>

    <div class="actions">
      <button v-if="canAnalyze" class="primary" :disabled="busy" @click="$emit('analyze')">
        {{ status === 'open' ? 'Analyze' : 'Analyze again' }}
      </button>
      <template v-if="status === 'awaiting_approval'">
        <button class="primary" :disabled="busy" @click="$emit('decide', true)">
          {{ githubRepository ? `Approve and create issue in ${githubRepository}` : 'Approve (dry run)' }}
        </button>
        <button :disabled="busy" @click="$emit('decide', false)">Reject</button>
      </template>
      <button v-if="canResolve" :disabled="busy" @click="$emit('resolve')">Mark as resolved</button>
    </div>

    <section>
      <h3>Evidence</h3>
      <p v-if="incident.evidence.location"><code>{{ incident.evidence.location }}</code></p>
      <pre v-if="incident.evidence.source_code">{{ incident.evidence.source_code }}</pre>
      <details v-if="incident.evidence.traceback">
        <summary>Traceback</summary>
        <pre>{{ incident.evidence.traceback }}</pre>
      </details>
      <details v-if="incident.evidence.logs.length">
        <summary>Logs of the request</summary>
        <pre>{{ incident.evidence.logs.map((log) => `${log.level} ${log.message}`).join('\n') }}</pre>
      </details>
      <pre v-if="incident.evidence.alert">{{ JSON.stringify(incident.evidence.alert, null, 2) }}</pre>
    </section>
  </article>
</template>
