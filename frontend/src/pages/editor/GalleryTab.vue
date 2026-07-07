<script setup>
import { FileUploader, Button } from 'frappe-ui'

const props = defineProps({ doc: Object })

const addImage = (file) => props.doc.gallery.push({ image: file.file_url, caption: '' })
const removeImage = (index) => props.doc.gallery.splice(index, 1)
</script>

<template>
  <div class="space-y-5">
    <div class="flex items-center justify-between">
      <h3 class="text-lg font-medium text-ink-gray-8">Gallery</h3>
      <FileUploader @success="addImage">
        <template #default="{ openFileSelector, uploading, progress }">
          <Button
            icon-left="lucide-image-plus"
            :loading="uploading"
            :label="uploading ? `Uploading ${progress}%` : 'Add Image'"
            @click="openFileSelector"
          />
        </template>
      </FileUploader>
    </div>

    <p v-if="!doc.gallery.length" class="text-sm text-ink-gray-5">No images yet.</p>
    <div v-else class="grid grid-cols-2 gap-4 sm:grid-cols-3">
      <div
        v-for="(row, index) in doc.gallery"
        :key="index"
        class="overflow-hidden rounded border border-outline-gray-2"
      >
        <img :src="row.image" class="h-32 w-full object-cover" />
        <div class="flex items-center gap-1 p-2">
          <input
            v-model="row.caption"
            placeholder="Caption"
            class="min-w-0 flex-1 bg-transparent text-sm text-ink-gray-7 outline-none"
          />
          <Button variant="ghost" theme="red" icon="lucide-trash-2" @click="removeImage(index)" />
        </div>
      </div>
    </div>
  </div>
</template>
