<script setup>
import { FormControl, Button } from 'frappe-ui'
import TimeField from './TimeField.vue'

const props = defineProps({ doc: Object })

const addRule = () =>
  props.doc.pricing_rules.push({ label: '', day_type: 'All', surcharge_amount: 0 })

const removeRule = (index) => props.doc.pricing_rules.splice(index, 1)
</script>

<template>
  <div class="space-y-4">
    <div class="flex items-center justify-between">
      <div>
        <h3 class="text-lg font-medium text-ink-gray-8">Pricing Rules</h3>
        <p class="text-sm text-ink-gray-5">Surcharges added to the base price when a slot matches.</p>
      </div>
      <Button variant="subtle" icon-left="lucide-plus" label="Add Rule" @click="addRule" />
    </div>

    <p v-if="!doc.pricing_rules.length" class="text-sm text-ink-gray-5">
      No pricing rules — every slot is charged the base price.
    </p>
    <div v-else class="space-y-3">
      <div
        v-for="(row, index) in doc.pricing_rules"
        :key="index"
        class="flex flex-wrap items-end gap-3 rounded border border-outline-gray-2 p-3"
      >
        <FormControl v-model="row.label" label="Label" placeholder="Weekend evenings" />
        <FormControl
          v-model="row.day_type"
          type="select"
          label="Day Type"
          :options="['All', 'Weekday', 'Weekend']"
        />
        <TimeField v-model="row.from_time" label="From" />
        <TimeField v-model="row.to_time" label="To" />
        <FormControl v-model="row.surcharge_amount" type="number" label="Surcharge (₹)" />
        <Button variant="ghost" theme="red" icon="lucide-trash-2" @click="removeRule(index)" />
      </div>
    </div>
  </div>
</template>
