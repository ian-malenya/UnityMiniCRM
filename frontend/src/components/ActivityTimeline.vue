<script setup>
import { ref, onMounted, computed } from 'vue'
import { crmService } from '../services/api'

const props = defineProps({
  entityType: String,
  entityId: [String, Number],
  limit: {
    type: Number,
    default: 20
  },
  showFilters: {
    type: Boolean,
    default: true
  }
})

const activities = ref([])
const loading = ref(true)
const filterAction = ref('all')
const filterEntityType = ref('all')

const actionOptions = [
  { value: 'all', title: 'All Actions' },
  { value: 'created', title: 'Created' },
  { value: 'updated', title: 'Updated' },
  { value: 'deleted', title: 'Deleted' }
]

const entityTypeOptions = [
  { value: 'all', title: 'All Types' },
  { value: 'contact', title: 'Contacts' },
  { value: 'company', title: 'Companies' },
  { value: 'deal', title: 'Deals' },
  { value: 'task', title: 'Tasks' }
]

const filteredActivities = computed(() => {
  let filtered = activities.value

  if (filterAction.value !== 'all') {
    filtered = filtered.filter(a => a.action === filterAction.value)
  }

  if (filterEntityType.value !== 'all') {
    filtered = filtered.filter(a => a.entity_type === filterEntityType.value)
  }

  return filtered.slice(0, props.limit)
})

onMounted(async () => {
  await loadActivities()
})

const loadActivities = async () => {
  loading.value = true
  try {
    if (props.entityType && props.entityId) {
      activities.value = await crmService.getActivitiesByEntity(props.entityType, props.entityId)
    } else {
      activities.value = await crmService.getRecentActivities()
    }
  } catch (error) {
    console.error('Failed to load activities:', error)
  } finally {
    loading.value = false
  }
}

const getActionIcon = (action) => {
  const icons = {
    created: 'mdi-plus-circle',
    updated: 'mdi-pencil-circle',
    deleted: 'mdi-delete-circle'
  }
  return icons[action] || 'mdi-information'
}

const getActionColor = (actionColor) => {
  return actionColor || 'primary'
}

const getEntityIcon = (entityType) => {
  const icons = {
    contact: 'mdi-account',
    company: 'mdi-office-building',
    deal: 'mdi-handshake',
    task: 'mdi-checkbox-marked-circle'
  }
  return icons[entityType] || 'mdi-file'
}

const formatChanges = (changes) => {
  if (!changes || Object.keys(changes).length === 0) return null
  
  return Object.entries(changes).map(([field, change]) => ({
    field: field.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase()),
    old: change.old || 'None',
    new: change.new || 'None'
  }))
}

defineExpose({ loadActivities })
</script>

<template>
  <v-card elevation="2">
    <v-card-title class="d-flex align-center pa-4 bg-grey-lighten-4">
      <v-icon class="mr-2" color="primary">mdi-history</v-icon>
      <span class="text-h6 font-weight-bold">Activity Timeline</span>
    </v-card-title>

    <v-divider></v-divider>

    <v-card-text v-if="showFilters" class="pa-4">
      <v-row dense>
        <v-col cols="12" sm="6">
          <v-select
            v-model="filterAction"
            :items="actionOptions"
            label="Filter by action"
            variant="outlined"
            density="compact"
            hide-details
          ></v-select>
        </v-col>
        <v-col cols="12" sm="6">
          <v-select
            v-model="filterEntityType"
            :items="entityTypeOptions"
            label="Filter by type"
            variant="outlined"
            density="compact"
            hide-details
          ></v-select>
        </v-col>
      </v-row>
    </v-card-text>

    <v-divider v-if="showFilters"></v-divider>

    <v-card-text v-if="loading" class="text-center py-8">
      <v-progress-circular indeterminate color="primary" size="48"></v-progress-circular>
    </v-card-text>

    <v-card-text v-else-if="filteredActivities.length === 0" class="text-center py-8">
      <v-icon size="64" color="grey-lighten-1" class="mb-3">mdi-history</v-icon>
      <p class="text-h6 text-grey">No activities found</p>
    </v-card-text>

    <v-timeline v-else side="end" density="compact" class="pa-4">
      <v-timeline-item
        v-for="activity in filteredActivities"
        :key="activity.id"
        :dot-color="getActionColor(activity.action_color)"
        size="small"
      >
        <template v-slot:icon>
          <v-icon size="small">{{ getActionIcon(activity.action) }}</v-icon>
        </template>

        <v-card elevation="1" class="mb-2">
          <v-card-text class="pa-3">
            <div class="d-flex align-center mb-2">
              <v-chip
                :color="getActionColor(activity.action_color)"
                size="x-small"
                class="mr-2"
              >
                {{ activity.action }}
              </v-chip>
              <v-chip size="x-small" variant="tonal" class="mr-2">
                <v-icon start size="x-small">{{ getEntityIcon(activity.entity_type) }}</v-icon>
                {{ activity.entity_type }}
              </v-chip>
              <v-spacer></v-spacer>
              <span class="text-caption text-grey">{{ activity.time_ago }}</span>
            </div>

            <p class="text-body-2 mb-2">
              <strong>{{ activity.user_full_name }}</strong>
              {{ activity.action }}
              <strong>{{ activity.entity_name }}</strong>
            </p>

            <div v-if="activity.changes && formatChanges(activity.changes)" class="mt-2">
              <v-expansion-panels variant="accordion" density="compact">
                <v-expansion-panel>
                  <v-expansion-panel-title class="text-caption">
                    <v-icon start size="small">mdi-file-document-edit</v-icon>
                    View Changes ({{ Object.keys(activity.changes).length }})
                  </v-expansion-panel-title>
                  <v-expansion-panel-text>
                    <v-table density="compact">
                      <thead>
                        <tr>
                          <th>Field</th>
                          <th>Old Value</th>
                          <th>New Value</th>
                        </tr>
                      </thead>
                      <tbody>
                        <tr v-for="change in formatChanges(activity.changes)" :key="change.field">
                          <td class="font-weight-bold">{{ change.field }}</td>
                          <td class="text-grey">{{ change.old }}</td>
                          <td class="text-primary">{{ change.new }}</td>
                        </tr>
                      </tbody>
                    </v-table>
                  </v-expansion-panel-text>
                </v-expansion-panel>
              </v-expansion-panels>
            </div>
          </v-card-text>
        </v-card>
      </v-timeline-item>
    </v-timeline>
  </v-card>
</template>

<style scoped>
.v-timeline {
  padding-top: 0;
}
</style>