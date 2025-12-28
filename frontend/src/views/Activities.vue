<script setup>
import { ref, onMounted } from 'vue'
import ActivityTimeline from '../components/ActivityTimeline.vue'

const timelineRef = ref(null)

onMounted(async () => {
  // Component will auto-load on mount
})

const refreshActivities = () => {
  if (timelineRef.value) {
    timelineRef.value.loadActivities()
  }
}
</script>

<template>
  <v-container fluid class="pa-6">
    <v-row>
      <v-col cols="12">
        <div class="d-flex justify-space-between align-center mb-6">
          <div>
            <h1 class="text-h3 font-weight-bold text-navy mb-2">Activity Log</h1>
            <p class="text-h6 text-grey-darken-1">Track all changes across your CRM</p>
          </div>
          <v-btn
            color="primary"
            prepend-icon="mdi-refresh"
            @click="refreshActivities"
            elevation="2"
          >
            Refresh
          </v-btn>
        </div>
      </v-col>
    </v-row>

    <v-row>
      <v-col cols="12">
        <ActivityTimeline ref="timelineRef" :limit="50" :show-filters="true" />
      </v-col>
    </v-row>
  </v-container>
</template>

<style scoped>
.text-navy {
  color: #1a237e;
}
</style>