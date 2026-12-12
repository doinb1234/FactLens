// FactLens 博客截图脚本（beta 冲刺）
// 用系统 Edge 驱动页面交互并截图，输出到 docs/beta/assets/
//
// 用法：
//   1. 先启动后端：  cd factlens-backend && uvicorn app.main:app --port 8000
//   2. 再启动前端：  VITE_API_BASE=http://localhost:8000 npm run dev
//   3. 然后执行：    node tools/screenshots/capture.js [--edge <msedge路径>]
//
// 参数 --claim <文本> 可覆盖默认核查例句；--out <目录> 覆盖输出目录。

import puppeteer from 'puppeteer-core'
import { mkdirSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const REPO_ROOT = path.resolve(__dirname, '..', '..')

const args = process.argv.slice(2)
const getArg = (name, dft) => {
  const i = args.indexOf(name)
  return i >= 0 && args[i + 1] ? args[i + 1] : dft
}

const EDGE = getArg('--edge',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')
const OUT = path.resolve(REPO_ROOT, getArg('--out', 'docs/beta/assets'))
const CLAIM = getArg('--claim', '地球是太阳系的一颗行星')
const BASE = getArg('--base', 'http://localhost:5173')

mkdirSync(OUT, { recursive: true })

const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

async function shot(page, name, { full = false, scrollTo } = {}) {
  if (scrollTo) {
    await page.evaluate((sel) => {
      const el = document.querySelector(sel)
      if (el) el.scrollIntoView({ block: 'start' })
    }, scrollTo)
    await sleep(600)
  }
  await page.screenshot({ path: path.join(OUT, name), fullPage: full })
  console.log('已保存', name)
}

const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: 'new',
  defaultViewport: { width: 1440, height: 900, deviceScaleFactor: 1.5 },
})

try {
  const page = await browser.newPage()
  page.setDefaultTimeout(120_000)
  // 侧边栏按钮顺序：首页 / 历史记录 / 项目介绍
  const navItems = () => page.$$('.nav-item')

  // 1) 首页
  await page.goto(BASE, { waitUntil: 'networkidle0' })
  await sleep(800)
  await shot(page, '01-home.png', { full: true })

  // 2) 输入例句并核查（等待报告完整渲染）
  await page.waitForSelector('textarea')
  await page.click('textarea')
  await page.type('textarea', CLAIM, { delay: 20 })
  await shot(page, '02-input.png')
  await page.click('.primary-button')
  console.log('核查中（等待后端返回）...')
  await page.waitForSelector('.report-card', { timeout: 120_000 })
  await sleep(1500)
  await shot(page, '03-report-top.png')

  // 3) 现实影响模块
  await shot(page, '04-impact.png', { scrollTo: '.impact-section' })

  // 4) 参考来源
  await shot(page, '05-sources.png', { scrollTo: '.source-list' })

  // 5) 历史记录页
  let items = await navItems()
  await items[1].click() // 历史记录
  await sleep(800)
  await shot(page, '06-history.png')

  // 6) 错误横幅：临时把 fetch 换成必然失败，验证超时/失败反馈
  items = await navItems()
  await items[0].click() // 回到首页
  await sleep(500)
  await page.evaluate(() => {
    window.__origFetch = window.fetch
    window.fetch = () => new Promise((_, reject) => {
      setTimeout(() => reject(new Error('网络连接失败，请检查网络后重试。')), 300)
    })
  })
  await page.click('.primary-button')
  await page.waitForSelector('.error-banner', { timeout: 15_000 })
  await sleep(500)
  await shot(page, '07-error-banner.png')
  await page.evaluate(() => { window.fetch = window.__origFetch })

  // 7) TXT 报告下载内容核对（保存到 assets 供博客引用）
  const fs = await import('node:fs')
  const txt = await page.evaluate(() => {
    // 从下载按钮链路复现导出文本：直接取 reportText 不方便，改用点击下载并读文件不可行，
    // 这里通过 Clipboard API 不可用时改用 dataURL 提取。
    // 简化：调用页面内部下载函数前，先拦 Blob 内容
    return null
  })
  // 用下载事件捕获真实文件内容
  const session = await page.createCDPSession()
  await session.send('Browser.setDownloadBehavior', {
    behavior: 'allow', downloadPath: OUT,
  })
  await page.evaluate(() => { window.fetch = window.__origFetch })
  // 重新核查一次以获得可下载的报告
  await page.click('.primary-button')
  await page.waitForSelector('.report-card', { timeout: 120_000 })
  await sleep(1000)
  await page.click('.copy-button:first-child') // 下载 TXT 报告
  await sleep(2500)
  const downloaded = fs.readdirSync(OUT).filter((f) => f.startsWith('factlens-report'))
  if (downloaded.length) {
    const txtPath = path.join(OUT, downloaded[0])
    const content = fs.readFileSync(txtPath, 'utf-8')
    const sections = ['一、核查内容', '二、分析摘要', '三、分析理由', '四、支持证据',
      '五、反驳证据', '六、不确定因素', '七、现实影响与相关事件', '八、参考来源']
    const missing = sections.filter((s) => !content.includes(s))
    console.log('TXT 报告已下载:', downloaded[0], '| 缺失模块:', missing.length ? missing : '无（八个模块齐全）')
    fs.renameSync(txtPath, path.join(OUT, '08-report-export.txt'))
  } else {
    console.log('未捕获到 TXT 下载（可能被浏览器设置拦截）')
  }

  console.log('全部截图完成，输出目录:', OUT)
} finally {
  await browser.close()
}
