
import { createApp } from 'vue'
import App from './App.vue'
import router from './router'

// element-plus 组件与样式由 unplugin 按需引入（见 vite.config.js），
// 不再全量引入 element-plus，减小打包体积。

const app = createApp(App)

app.use(router)

app.mount('#app')
