<script setup>
import { FormControl, FileUploader, Button } from 'frappe-ui'

defineProps({ doc: Object })
</script>

<template>
  <div class="space-y-6">
    <div class="grid gap-4 sm:grid-cols-2">
      <FormControl v-model="doc.venue_name" label="Venue Name" required />
      <FormControl v-model="doc.city" label="City" />
      <FormControl v-model="doc.contact_phone" label="Contact Phone" />
      <FormControl v-model="doc.base_price" type="number" label="Base Price (₹ per slot)" />
    </div>

    <FormControl v-model="doc.address" type="textarea" label="Address" />
    <FormControl v-model="doc.description" type="textarea" label="Description" :rows="4" />
    <FormControl v-model="doc.rules" type="textarea" label="Booking Rules" :rows="4" />

    <div>
      <p class="mb-2 text-sm text-ink-gray-6">Cover Image</p>
      <div class="flex items-center gap-4">
        <img
          v-if="doc.cover_image"
          :src="doc.cover_image"
          class="h-20 w-32 rounded border border-outline-gray-2 object-cover"
        />
        <FileUploader @success="(file) => (doc.cover_image = file.file_url)">
          <template #default="{ openFileSelector, uploading, progress }">
            <Button
              icon-left="lucide-upload"
              :loading="uploading"
              :label="uploading ? `Uploading ${progress}%` : 'Upload'"
              @click="openFileSelector"
            />
          </template>
        </FileUploader>
        <Button
          v-if="doc.cover_image"
          variant="ghost"
          theme="red"
          label="Remove"
          @click="doc.cover_image = ''"
        />
      </div>
    </div>
  </div>
</template>
