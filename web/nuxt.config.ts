const apiProxyTarget =
  process.env.NUXT_API_PROXY || 'http://localhost:8100'

export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',

  devtools: {
    enabled: false,
  },

  ssr: false,

  app: {
    head: {
      title: 'Retailer',

      titleTemplate: '%s | Retailer',

      htmlAttrs: {
        lang: 'ru',
      },

      meta: [
        {
          name: 'viewport',
          content: 'width=device-width, initial-scale=1',
        },
      ],
    },
  },

  nitro: {
    routeRules: {
      '/api/**': {
        proxy: `${apiProxyTarget}/**`,
      },
    },
  },

  css: [
    '~/assets/styles/index.scss',
  ],

  modules: [
    '@nuxt/icon',
    '@pinia/nuxt',
  ],

  components: [
    {
      path: '~/components',
    },
    {
      path: '~/components/ui',
    },
  ],

  icon: {
    localApiEndpoint: '/_nuxt_icon',
  },

  typescript: {
    strict: true,
  },
})