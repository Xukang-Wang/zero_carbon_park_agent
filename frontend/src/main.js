import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'

const app = createApp(App)
let specialistReady = false
const workspacePaths = new Set(['/missions', '/management', '/', '/panorama', '/frontier', '/agents', '/scenarios', '/carbon-analysis', '/data-center', '/work-orders'])
router.beforeEach(async to => {
  if (!workspacePaths.has(to.path) && !specialistReady) {
    const [{ default: ElementPlus }] = await Promise.all([import('element-plus'), import('element-plus/dist/index.css')])
    app.use(ElementPlus)
    specialistReady = true
  }
})
app.use(createPinia())
app.use(router)
app.mount('#app')
