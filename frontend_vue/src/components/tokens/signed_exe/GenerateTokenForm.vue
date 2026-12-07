<template>
  <BaseGenerateTokenSettings setting-type="Canarytoken">
    <BaseLabel
      id="signed_exe"
      class="text-center"
      >Upload your file</BaseLabel
    >
    <BaseUploadFile
      id="signed_exe"
      info-allowed-file="EXE, DLL"
    />
  </BaseGenerateTokenSettings>
  <GenerateTokenSettingsNotifications
    memo-helper-example="Tokened whoami.exe on web server WEB01"
  />
  <BaseFormTextField
    v-if="cloudflareSiteKey"
    v-show="false"
    id="cf_turnstile_response"
    type="text"
    label="cf_turnstile_response"
    :value="turnstileResponse"
    required
  />
  <vue-turnstile
    v-if="cloudflareSiteKey"
    v-model="turnstileResponse"
    class="flex align-center justify-center mt-24"
    :site-key="cloudflareSiteKey"
    theme="light"
  />
</template>

<script setup lang="ts">
import GenerateTokenSettingsNotifications from '@/components/ui/GenerateTokenSettingsNotifications.vue';
import VueTurnstile from 'vue-turnstile';
import { ref } from 'vue';

const cloudflareSiteKey: string = import.meta.env.VITE_CLOUDFLARE_TURNSTILE_SITE_KEY;
const turnstileResponse = ref('');
</script>
