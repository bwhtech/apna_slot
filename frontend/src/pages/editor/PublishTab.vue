<script setup>
import { computed } from 'vue'
import { Button, Badge, confirmDialog, toast } from 'frappe-ui'
import { publishVenue, unpublishVenue } from '../../publisher'

const props = defineProps({ doc: Object })
const emit = defineEmits(['reload'])

const shareUrl = computed(() => `${window.location.origin}/v/${props.doc.slug}`)
const isPublished = computed(() => props.doc.status === 'Published')

const statusTheme = (status) =>
  ({ Published: 'green', Unpublished: 'orange', Draft: 'gray' })[status] || 'gray'

function doPublish() {
  confirmDialog({
    title: 'Publish this venue?',
    message: 'It becomes publicly bookable at its shareable link.',
    onConfirm: async ({ hideDialog }) => {
      try {
        await publishVenue(props.doc.name)
        toast.success('Published')
        hideDialog()
        emit('reload')
      } catch (error) {
        toast.error(error.messages?.[0] || 'Publish failed')
      }
    },
  })
}

function doUnpublish() {
  confirmDialog({
    title: 'Unpublish this venue?',
    message: 'It will no longer be publicly bookable.',
    onConfirm: async ({ hideDialog }) => {
      await unpublishVenue(props.doc.name)
      toast.success('Unpublished')
      hideDialog()
      emit('reload')
    },
  })
}

async function copyLink() {
  await navigator.clipboard.writeText(shareUrl.value)
  toast.success('Link copied')
}
</script>

<template>
  <div class="max-w-xl space-y-6">
    <div class="flex items-center gap-3">
      <span class="text-ink-gray-6">Status</span>
      <Badge :label="doc.status" :theme="statusTheme(doc.status)" variant="subtle" size="lg" />
    </div>

    <p class="text-sm text-ink-gray-5">
      Publishing needs at least one active resource and one open weekday. Save your changes first.
    </p>

    <div class="flex gap-2">
      <Button
        v-if="!isPublished"
        variant="solid"
        theme="green"
        icon-left="lucide-globe"
        label="Publish Venue"
        @click="doPublish"
      />
      <Button v-else variant="subtle" theme="red" label="Unpublish" @click="doUnpublish" />
    </div>

    <div v-if="isPublished" class="rounded border border-outline-gray-2 p-4">
      <p class="mb-2 text-sm text-ink-gray-6">Shareable link</p>
      <div class="flex items-center gap-2">
        <a :href="shareUrl" target="_blank" class="truncate text-ink-blue-6 hover:underline">
          {{ shareUrl }}
        </a>
        <Button variant="ghost" icon="lucide-copy" aria-label="Copy link" @click="copyLink" />
      </div>
    </div>
  </div>
</template>
