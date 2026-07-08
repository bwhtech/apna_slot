<script setup>
import { ref, computed } from 'vue'
import { call, Button, FormControl, toast } from 'frappe-ui'
import StarRating from '../../components/StarRating.vue'

const props = defineProps({ order: { type: Object, required: true } })
const emit = defineEmits(['reviewed'])

const rating = ref(0)
const comment = ref('')
const saving = ref(false)

// Review the first confirmed slot that has not been reviewed yet.
const target = computed(() =>
  props.order.lines.find((line) => line.status === 'Confirmed' && !line.reviewed),
)
const alreadyReviewed = computed(() => props.order.lines.some((line) => line.reviewed))

async function submit() {
  if (!rating.value || !target.value) return
  saving.value = true
  try {
    await call('apna_slot.api.public.create_review', {
      booking: target.value.name,
      rating: rating.value,
      comment: comment.value,
    })
    toast.success('Thanks for your review!')
    emit('reviewed', target.value.name)
    rating.value = 0
    comment.value = ''
  } catch (e) {
    toast.error(e.messages?.[0] || 'Could not submit review.')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <section class="mt-8 rounded-lg border border-outline-gray-2 p-4">
    <h2 class="text-sm font-medium text-ink-gray-8">Rate your experience</h2>

    <template v-if="target">
      <div class="mt-3">
        <StarRating v-model="rating" />
      </div>
      <FormControl
        v-model="comment"
        class="mt-3"
        type="textarea"
        :rows="3"
        label="Comment (optional)"
        placeholder="How was your visit?"
      />
      <Button
        class="mt-3"
        variant="solid"
        theme="gray"
        label="Submit review"
        :loading="saving"
        :disabled="!rating"
        @click="submit"
      />
    </template>

    <p v-else-if="alreadyReviewed" class="mt-2 text-sm text-ink-green-6">
      Thanks — your review has been submitted.
    </p>
  </section>
</template>
