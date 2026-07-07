<script setup>
import { FormControl, Button, Checkbox } from 'frappe-ui'
import TimeField from './TimeField.vue'

const props = defineProps({ doc: Object })

const addException = () =>
  props.doc.availability_exceptions.push({ exception_type: 'Closed', date: '' })

const removeException = (index) => props.doc.availability_exceptions.splice(index, 1)
</script>

<template>
  <div class="space-y-8">
    <section>
      <h3 class="mb-3 text-lg font-medium text-ink-gray-8">Weekly Hours</h3>
      <div class="divide-y divide-outline-gray-1 border-y border-outline-gray-1">
        <div
          v-for="row in doc.weekly_availability"
          :key="row.weekday"
          class="flex flex-wrap items-center gap-4 py-3"
        >
          <div class="w-24 font-medium text-ink-gray-7">{{ row.weekday }}</div>
          <Checkbox v-model="row.is_open" label="Open" />
          <template v-if="row.is_open">
            <TimeField v-model="row.open_time" label="Open" />
            <TimeField v-model="row.close_time" label="Close" />
            <label class="flex flex-col gap-1">
              <span class="text-xs text-ink-gray-5">Slot (min)</span>
              <input
                v-model.number="row.slot_duration_minutes"
                type="number"
                class="w-20 rounded border border-outline-gray-2 bg-surface-white px-2 py-1 text-sm text-ink-gray-8"
              />
            </label>
          </template>
          <span v-else class="text-sm text-ink-gray-5">Closed</span>
        </div>
      </div>
    </section>

    <section>
      <div class="mb-3 flex items-center justify-between">
        <h3 class="text-lg font-medium text-ink-gray-8">Date Exceptions</h3>
        <Button variant="subtle" icon-left="lucide-plus" label="Add" @click="addException" />
      </div>
      <p v-if="!doc.availability_exceptions.length" class="text-sm text-ink-gray-5">
        No exceptions.
      </p>
      <div v-else class="space-y-3">
        <div
          v-for="(row, index) in doc.availability_exceptions"
          :key="index"
          class="flex flex-wrap items-end gap-3 rounded border border-outline-gray-2 p-3"
        >
          <label class="flex flex-col gap-1">
            <span class="text-xs text-ink-gray-5">Date</span>
            <input
              v-model="row.date"
              type="date"
              class="rounded border border-outline-gray-2 bg-surface-white px-2 py-1 text-sm text-ink-gray-8"
            />
          </label>
          <FormControl
            v-model="row.exception_type"
            type="select"
            label="Type"
            :options="['Closed', 'Special Hours']"
          />
          <template v-if="row.exception_type === 'Special Hours'">
            <TimeField v-model="row.open_time" label="Open" />
            <TimeField v-model="row.close_time" label="Close" />
          </template>
          <Button variant="ghost" theme="red" icon="lucide-trash-2" @click="removeException(index)" />
        </div>
      </div>
    </section>
  </div>
</template>
