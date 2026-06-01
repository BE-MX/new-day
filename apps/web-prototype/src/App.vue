<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Bell,
  Check,
  CircleCheck,
  Clock,
  Connection,
  DataLine,
  Document,
  Download,
  Files,
  Folder,
  Link,
  More,
  Plus,
  Search,
  Setting,
  Tickets,
  Upload,
  Warning
} from '@element-plus/icons-vue'
import {
  createTask,
  deleteFile,
  fileDownloadUrl,
  fileVersionDownloadUrl,
  getMe,
  listFileVersions,
  getFile,
  getTask,
  linkFileToTask,
  listFiles,
  listTasks,
  login,
  logout,
  searchAll,
  unlinkFileFromTask,
  uploadFile,
  updateFile,
  updateTask,
  updateTaskStatus as patchTaskStatus,
  type ApiFile,
  type ApiFileVersion,
  type ApiTask
} from './services/api'

type ViewKey = 'today' | 'tasks' | 'files' | 'search' | 'agents' | 'settings'
type TaskStatus = 'Inbox' | 'Next' | 'Doing' | 'Done' | 'Archived'

interface TaskItem {
  id: string
  title: string
  description: string
  status: TaskStatus
  priority: 'High' | 'Medium' | 'Low'
  due: string
  source: string
  files: number
  updated: string
  tags: string[]
}

interface FileItem {
  id: string
  name: string
  path: string
  type: string
  size: string
  version: string
  source: string
  status: 'ready' | 'processing' | 'failed'
  updated: string
  linkedTasks: string[]
  tags: string[]
}

const activeView = ref<ViewKey>('today')
const selectedStatus = ref<TaskStatus | 'All'>('All')
const selectedTaskId = ref('task_001')
const selectedFileId = ref('file_001')
const searchText = ref('')
const isLoading = ref(false)
const apiError = ref('')
const isAuthenticated = ref(false)
const isAuthChecking = ref(true)
const isTaskDialogOpen = ref(false)
const isUploadDialogOpen = ref(false)
const isFileEditDialogOpen = ref(false)
const isLinkDialogOpen = ref(false)
const isSubmitting = ref(false)
const taskDialogMode = ref<'create' | 'edit'>('create')
const uploadInputRef = ref<HTMLInputElement | null>(null)
const selectedUploadFile = ref<File | null>(null)
const fileVersions = ref<ApiFileVersion[]>([])
const searchResults = ref<Array<{ type: 'task' | 'file'; id: string; title: string; snippet: string }>>([])
const isSearching = ref(false)

const taskForm = ref({
  id: '',
  title: '',
  description: '',
  status: 'Inbox' as TaskStatus,
  priority: 'Medium' as 'High' | 'Medium' | 'Low',
  due_at: '',
  tags: ''
})

const fileEditForm = ref({
  logicalPath: '',
  tags: '',
  summary: ''
})

const linkForm = ref({
  taskId: '',
  relationType: 'reference' as 'reference' | 'input' | 'output'
})

const uploadForm = ref({
  logicalPath: '/Manual/Inbox/',
  source: 'manual' as 'manual' | 'openclaw' | 'cli' | 'mcp',
  taskId: '',
  tags: '',
  summary: ''
})

const loginForm = ref({
  username: 'owner',
  password: ''
})

const navItems = [
  { key: 'today', label: 'Today', icon: DataLine },
  { key: 'tasks', label: 'Tasks', icon: Tickets },
  { key: 'files', label: 'Files', icon: Folder },
  { key: 'search', label: 'Search', icon: Search },
  { key: 'agents', label: 'Agents', icon: Connection },
  { key: 'settings', label: 'Settings', icon: Setting }
] as const

const mockTasks: TaskItem[] = [
  {
    id: 'task_001',
    title: '整理 OPENCLAW 本周输出文档',
    description: '检查自动归档结果，把研究报告和操作手册关联到正确目录。',
    status: 'Next',
    priority: 'High',
    due: '今天 18:00',
    source: 'OPENCLAW',
    files: 6,
    updated: '12 分钟前',
    tags: ['openclaw', '整理']
  },
  {
    id: 'task_002',
    title: '确认 Mac mini 部署路径',
    description: '确定 storage、database、backup 的实际位置和备份策略。',
    status: 'Doing',
    priority: 'Medium',
    due: '明天',
    source: 'Manual',
    files: 2,
    updated: '38 分钟前',
    tags: ['部署']
  },
  {
    id: 'task_003',
    title: '生成竞品资料摘要',
    description: '让 Agent 汇总 Nextcloud、Seafile、FileBrowser 的适配差异。',
    status: 'Inbox',
    priority: 'Medium',
    due: '本周',
    source: 'OPENCLAW',
    files: 4,
    updated: '1 小时前',
    tags: ['调研']
  },
  {
    id: 'task_004',
    title: '移动端任务状态验证',
    description: '检查手机浏览器里任务详情、下载按钮和状态切换是否顺手。',
    status: 'Done',
    priority: 'Low',
    due: '昨天',
    source: 'Manual',
    files: 1,
    updated: '昨天',
    tags: ['体验']
  }
]

const mockFiles: FileItem[] = [
  {
    id: 'file_001',
    name: 'openclaw-output-index.md',
    path: '/OPENCLAW/2026/06/Inbox/openclaw-output-index.md',
    type: 'Markdown',
    size: '42 KB',
    version: 'v3',
    source: 'OPENCLAW',
    status: 'ready',
    updated: '8 分钟前',
    linkedTasks: ['task_001', 'task_003'],
    tags: ['openclaw', 'index']
  },
  {
    id: 'file_002',
    name: 'mvp-architecture.pdf',
    path: '/Manual/Architecture/mvp-architecture.pdf',
    type: 'PDF',
    size: '1.8 MB',
    version: 'v2',
    source: 'Manual',
    status: 'ready',
    updated: '26 分钟前',
    linkedTasks: ['task_002'],
    tags: ['架构']
  },
  {
    id: 'file_003',
    name: 'nextcloud-evaluation.docx',
    path: '/OPENCLAW/2026/06/Research/nextcloud-evaluation.docx',
    type: 'DOCX',
    size: '768 KB',
    version: 'v1',
    source: 'OPENCLAW',
    status: 'processing',
    updated: '33 分钟前',
    linkedTasks: ['task_003'],
    tags: ['调研']
  },
  {
    id: 'file_004',
    name: 'storage-map.csv',
    path: '/Manual/Ops/storage-map.csv',
    type: 'CSV',
    size: '18 KB',
    version: 'v1',
    source: 'CLI',
    status: 'failed',
    updated: '2 小时前',
    linkedTasks: ['task_002'],
    tags: ['部署']
  }
]

const tasks = ref<TaskItem[]>(mockTasks)
const files = ref<FileItem[]>(mockFiles)

const filteredTasks = computed(() => {
  const byStatus = selectedStatus.value === 'All'
    ? tasks.value
    : tasks.value.filter((task) => task.status === selectedStatus.value)

  if (!searchText.value.trim()) return byStatus

  const keyword = searchText.value.trim().toLowerCase()
  return byStatus.filter((task) =>
    [task.title, task.description, task.source, ...task.tags].some((text) => text.toLowerCase().includes(keyword))
  )
})

const filteredFiles = computed(() => {
  if (!searchText.value.trim()) return files.value

  const keyword = searchText.value.trim().toLowerCase()
  return files.value.filter((file) =>
    [file.name, file.path, file.source, file.type, ...file.tags].some((text) => text.toLowerCase().includes(keyword))
  )
})

const selectedTask = computed(() => tasks.value.find((task) => task.id === selectedTaskId.value) ?? tasks.value[0])
const selectedFile = computed(() => files.value.find((file) => file.id === selectedFileId.value) ?? files.value[0])
const taskLinkedFiles = computed(() => files.value.filter((file) => file.linkedTasks.includes(selectedTask.value?.id ?? '')))
const fileLinkedTasks = computed(() => tasks.value.filter((task) => selectedFile.value?.linkedTasks.includes(task.id)))
const recentOpenclawFiles = computed(() => files.value.filter((file) => file.source === 'OPENCLAW'))
const displayedSearchResults = computed(() => {
  if (!searchText.value.trim()) {
    return [
      ...filteredTasks.value.map((task) => ({ type: 'task' as const, id: task.id, title: task.title, snippet: task.description })),
      ...filteredFiles.value.map((file) => ({ type: 'file' as const, id: file.id, title: file.name, snippet: file.path }))
    ]
  }
  return searchResults.value
})

const statusCounts = computed(() => {
  const counts: Record<TaskStatus | 'All', number> = { All: tasks.value.length, Inbox: 0, Next: 0, Doing: 0, Done: 0, Archived: 0 }
  for (const task of tasks.value) counts[task.status] += 1
  return counts
})

function formatSource(source: string) {
  if (source.toLowerCase() === 'openclaw') return 'OPENCLAW'
  if (source.toLowerCase() === 'manual') return 'Manual'
  return source.toUpperCase()
}

function formatBytes(size: number) {
  if (size < 1024) return `${size} B`
  if (size < 1024 * 1024) return `${Math.round(size / 1024)} KB`
  return `${(size / 1024 / 1024).toFixed(1)} MB`
}

function mimeToType(mimeType: string) {
  if (mimeType.includes('markdown')) return 'Markdown'
  if (mimeType.includes('pdf')) return 'PDF'
  if (mimeType.includes('word')) return 'DOCX'
  if (mimeType.includes('csv')) return 'CSV'
  if (mimeType.startsWith('text/')) return 'Text'
  return 'File'
}

function mapApiTask(task: ApiTask): TaskItem {
  return {
    id: task.id,
    title: task.title,
    description: task.description || '无描述',
    status: task.status,
    priority: task.priority,
    due: task.due_at ?? '未设置',
    source: formatSource(task.source),
    files: task.file_count ?? task.linked_files?.length ?? 0,
    updated: '刚刚同步',
    tags: task.tags ?? []
  }
}

function mapApiFile(file: ApiFile): FileItem {
  return {
    id: file.id,
    name: file.name,
    path: file.logical_path,
    type: mimeToType(file.mime_type),
    size: formatBytes(file.size),
    version: '当前',
    source: formatSource(file.source),
    status: file.status,
    updated: '刚刚同步',
    linkedTasks: file.linked_tasks?.map((task) => task.id) ?? [],
    tags: file.tags ?? []
  }
}

function parseTags(value: string) {
  return value
    .split(',')
    .map((tag) => tag.trim())
    .filter(Boolean)
}

async function loadDashboardData() {
  isLoading.value = true
  apiError.value = ''
  try {
    const [taskResponse, fileResponse] = await Promise.all([listTasks(), listFiles()])
    if (taskResponse.data.length) {
      tasks.value = taskResponse.data.map(mapApiTask)
      selectedTaskId.value = tasks.value[0].id
    }
    if (fileResponse.data.length) {
      files.value = fileResponse.data.map(mapApiFile)
      selectedFileId.value = files.value[0].id
    }
  } catch (error) {
    apiError.value = '后端暂不可用，当前显示本地原型数据。'
    console.error(error)
  } finally {
    isLoading.value = false
  }
}

async function checkSession() {
  isAuthChecking.value = true
  try {
    const response = await getMe()
    isAuthenticated.value = response.data.type !== 'anonymous'
    if (isAuthenticated.value) await loadDashboardData()
  } catch {
    isAuthenticated.value = false
  } finally {
    isAuthChecking.value = false
  }
}

async function submitLogin() {
  if (!loginForm.value.username.trim() || !loginForm.value.password) {
    ElMessage.warning('请输入用户名和密码')
    return
  }
  isSubmitting.value = true
  try {
    await login(loginForm.value)
    isAuthenticated.value = true
    await loadDashboardData()
    ElMessage.success('已登录')
  } catch (error) {
    ElMessage.error('登录失败')
    console.error(error)
  } finally {
    isSubmitting.value = false
  }
}

async function submitLogout() {
  try {
    await logout()
  } catch (error) {
    console.error(error)
  }
  isAuthenticated.value = false
}

function setView(view: ViewKey) {
  activeView.value = view
}

async function selectTask(task: TaskItem) {
  selectedTaskId.value = task.id
  if (task.id.startsWith('task_00')) return
  try {
    const response = await getTask(task.id)
    const index = tasks.value.findIndex((item) => item.id === task.id)
    if (index >= 0) tasks.value[index] = mapApiTask(response.data)
  } catch (error) {
    console.error(error)
  }
}

async function selectFile(file: FileItem) {
  selectedFileId.value = file.id
  if (file.id.startsWith('file_00')) {
    fileVersions.value = []
    return
  }
  try {
    const [response, versionsResponse] = await Promise.all([getFile(file.id), listFileVersions(file.id)])
    const index = files.value.findIndex((item) => item.id === file.id)
    if (index >= 0) files.value[index] = mapApiFile(response.data)
    fileVersions.value = versionsResponse.data
  } catch (error) {
    console.error(error)
  }
}

function openTaskDialog() {
  taskDialogMode.value = 'create'
  taskForm.value = {
    id: '',
    title: '',
    description: '',
    status: 'Inbox',
    priority: 'Medium',
    due_at: '',
    tags: ''
  }
  isTaskDialogOpen.value = true
}

function openTaskEditDialog() {
  const task = selectedTask.value
  if (!task || task.id.startsWith('task_00')) {
    ElMessage.info('原型任务不能编辑')
    return
  }
  taskDialogMode.value = 'edit'
  taskForm.value = {
    id: task.id,
    title: task.title,
    description: task.description,
    status: task.status,
    priority: task.priority,
    due_at: task.due === '未设置' ? '' : task.due,
    tags: task.tags.join(',')
  }
  isTaskDialogOpen.value = true
}

function openUploadDialog() {
  selectedUploadFile.value = null
  uploadForm.value = {
    logicalPath: '/Manual/Inbox/',
    source: 'manual',
    taskId: selectedTask.value?.id?.startsWith('task_00') ? '' : selectedTask.value?.id ?? '',
    tags: '',
    summary: ''
  }
  if (uploadInputRef.value) uploadInputRef.value.value = ''
  isUploadDialogOpen.value = true
}

async function submitTask() {
  if (!taskForm.value.title.trim()) {
    ElMessage.warning('请填写任务标题')
    return
  }
  isSubmitting.value = true
  try {
    const payload = {
      title: taskForm.value.title.trim(),
      description: taskForm.value.description.trim(),
      status: taskForm.value.status,
      priority: taskForm.value.priority,
      due_at: taskForm.value.due_at || null,
      tags: parseTags(taskForm.value.tags)
    }
    const response = taskDialogMode.value === 'edit'
      ? await updateTask(taskForm.value.id, payload)
      : await createTask({ ...payload, source: 'manual' })
    const task = mapApiTask(response.data)
    tasks.value = [task, ...tasks.value.filter((item) => item.id !== task.id)]
    selectedTaskId.value = task.id
    isTaskDialogOpen.value = false
    ElMessage.success(taskDialogMode.value === 'edit' ? '任务已更新' : '任务已创建')
  } catch (error) {
    ElMessage.error(taskDialogMode.value === 'edit' ? '任务更新失败' : '任务创建失败')
    console.error(error)
  } finally {
    isSubmitting.value = false
  }
}

function openFileEditDialog() {
  const file = selectedFile.value
  if (!file || file.id.startsWith('file_00')) {
    ElMessage.info('原型文件不能编辑')
    return
  }
  fileEditForm.value = {
    logicalPath: file.path,
    tags: file.tags.join(','),
    summary: ''
  }
  isFileEditDialogOpen.value = true
}

async function submitFileEdit() {
  const file = selectedFile.value
  if (!file) return
  isSubmitting.value = true
  try {
    const response = await updateFile(file.id, {
      logical_path: fileEditForm.value.logicalPath.trim(),
      tags: parseTags(fileEditForm.value.tags),
      summary: fileEditForm.value.summary.trim()
    })
    const updated = mapApiFile(response.data)
    files.value = [updated, ...files.value.filter((item) => item.id !== updated.id)]
    selectedFileId.value = updated.id
    isFileEditDialogOpen.value = false
    ElMessage.success('文件信息已更新')
  } catch (error) {
    ElMessage.error('文件更新失败')
    console.error(error)
  } finally {
    isSubmitting.value = false
  }
}

async function deleteSelectedFile() {
  const file = selectedFile.value
  if (!file || file.id.startsWith('file_00')) {
    ElMessage.info('原型文件不能删除')
    return
  }
  try {
    await ElMessageBox.confirm(`删除 ${file.name}？文件会进入软删除状态。`, '删除文件', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning'
    })
    await deleteFile(file.id)
    files.value = files.value.filter((item) => item.id !== file.id)
    selectedFileId.value = files.value[0]?.id ?? ''
    fileVersions.value = []
    ElMessage.success('文件已删除')
  } catch (error) {
    if (error !== 'cancel') console.error(error)
  }
}

function openLinkDialog() {
  if (!selectedFile.value || selectedFile.value.id.startsWith('file_00')) {
    ElMessage.info('原型文件不能关联任务')
    return
  }
  linkForm.value = {
    taskId: selectedTask.value?.id?.startsWith('task_00') ? '' : selectedTask.value?.id ?? '',
    relationType: 'reference'
  }
  isLinkDialogOpen.value = true
}

async function submitLinkFile() {
  if (!selectedFile.value || !linkForm.value.taskId) {
    ElMessage.warning('请选择任务')
    return
  }
  isSubmitting.value = true
  try {
    await linkFileToTask(linkForm.value.taskId, selectedFile.value.id, linkForm.value.relationType)
    await loadDashboardData()
    await selectFile(selectedFile.value)
    isLinkDialogOpen.value = false
    ElMessage.success('已关联任务')
  } catch (error) {
    ElMessage.error('关联失败')
    console.error(error)
  } finally {
    isSubmitting.value = false
  }
}

async function unlinkSelectedFileFromTask(taskId: string) {
  const file = selectedFile.value
  if (!file) return
  try {
    await unlinkFileFromTask(taskId, file.id)
    await loadDashboardData()
    await selectFile(file)
    ElMessage.success('已取消关联')
  } catch (error) {
    ElMessage.error('取消关联失败')
    console.error(error)
  }
}

function handleUploadFileChange(event: Event) {
  const target = event.target as HTMLInputElement
  selectedUploadFile.value = target.files?.[0] ?? null
  if (selectedUploadFile.value && uploadForm.value.logicalPath.endsWith('/')) {
    uploadForm.value.logicalPath = `${uploadForm.value.logicalPath}${selectedUploadFile.value.name}`
  }
}

async function submitUpload() {
  if (!selectedUploadFile.value) {
    ElMessage.warning('请选择文件')
    return
  }
  if (!uploadForm.value.logicalPath.trim()) {
    ElMessage.warning('请填写逻辑路径')
    return
  }
  isSubmitting.value = true
  try {
    const response = await uploadFile({
      file: selectedUploadFile.value,
      logicalPath: uploadForm.value.logicalPath.trim(),
      source: uploadForm.value.source,
      taskId: uploadForm.value.taskId || undefined,
      tags: parseTags(uploadForm.value.tags),
      summary: uploadForm.value.summary.trim()
    })
    const file = mapApiFile(response.data)
    files.value = [file, ...files.value.filter((item) => item.id !== file.id)]
    selectedFileId.value = file.id
    isUploadDialogOpen.value = false
    activeView.value = 'files'
    await selectFile(file)
    await loadDashboardData()
    ElMessage.success('文件已上传')
  } catch (error) {
    ElMessage.error('文件上传失败')
    console.error(error)
  } finally {
    isSubmitting.value = false
  }
}

function downloadSelectedFile() {
  if (!selectedFile.value || selectedFile.value.id.startsWith('file_00')) {
    ElMessage.info('原型文件没有真实下载地址')
    return
  }
  window.open(fileDownloadUrl(selectedFile.value.id), '_blank')
}

function downloadVersion(versionId: string) {
  if (!selectedFile.value) return
  window.open(fileVersionDownloadUrl(selectedFile.value.id, versionId), '_blank')
}

function openSearchResult(result: { type: 'task' | 'file'; id: string }) {
  if (result.type === 'task') {
    const task = tasks.value.find((item) => item.id === result.id)
    if (task) void selectTask(task)
    setView('tasks')
    return
  }

  const file = files.value.find((item) => item.id === result.id)
  if (file) void selectFile(file)
  setView('files')
}

let searchTimer: number | undefined
watch([searchText, activeView], () => {
  window.clearTimeout(searchTimer)
  if (activeView.value !== 'search' || !searchText.value.trim()) {
    searchResults.value = []
    return
  }
  searchTimer = window.setTimeout(async () => {
    isSearching.value = true
    try {
      const response = await searchAll(searchText.value.trim())
      searchResults.value = response.data
    } catch (error) {
      console.error(error)
    } finally {
      isSearching.value = false
    }
  }, 250)
})

async function updateTaskStatus(status: TaskStatus) {
  const task = tasks.value.find((item) => item.id === selectedTaskId.value)
  if (!task) return
  const previousStatus = task.status
  task.status = status
  if (task.id.startsWith('task_00')) return
  try {
    await patchTaskStatus(task.id, status)
    ElMessage.success('任务状态已更新')
  } catch (error) {
    task.status = previousStatus
    ElMessage.error('状态更新失败，已恢复原状态')
    console.error(error)
  }
}

function statusType(status: TaskStatus) {
  if (status === 'Done') return 'success'
  if (status === 'Doing') return 'warning'
  if (status === 'Next') return 'primary'
  if (status === 'Archived') return 'info'
  return 'info'
}

function fileStatusLabel(status: FileItem['status']) {
  return {
    ready: '可用',
    processing: '索引中',
    failed: '解析失败'
  }[status]
}

function fileStatusType(status: FileItem['status']) {
  return {
    ready: 'success',
    processing: 'warning',
    failed: 'danger'
  }[status]
}

onMounted(() => {
  void checkSession()
})
</script>

<template>
  <div v-if="isAuthChecking" class="login-screen">
    <div class="login-panel">
      <div class="brand-mark">N</div>
      <h1>NewDay</h1>
      <p>正在检查登录状态...</p>
    </div>
  </div>

  <div v-else-if="!isAuthenticated" class="login-screen">
    <div class="login-panel">
      <div class="brand-mark">N</div>
      <p class="eyebrow">Personal AI Workspace</p>
      <h1>NewDay</h1>
      <p>登录后管理 OPENCLAW 文档、任务和文件版本。</p>
      <el-form label-position="top" @submit.prevent="submitLogin">
        <el-form-item label="用户名">
          <el-input v-model="loginForm.username" autocomplete="username" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input v-model="loginForm.password" type="password" autocomplete="current-password" show-password @keyup.enter="submitLogin" />
        </el-form-item>
        <el-button type="primary" :loading="isSubmitting" class="login-button" @click="submitLogin">登录</el-button>
      </el-form>
      <span class="form-hint">本地开发默认密码：newday-local。部署时请设置 NEWDAY_OWNER_PASSWORD。</span>
    </div>
  </div>

  <div v-else class="app-shell">
    <aside class="side-nav">
      <div class="brand-block">
        <div class="brand-mark">N</div>
        <div>
          <strong>NewDay</strong>
          <span>AI Workspace</span>
        </div>
      </div>

      <nav class="nav-list">
        <button
          v-for="item in navItems"
          :key="item.key"
          class="nav-item"
          :class="{ active: activeView === item.key }"
          type="button"
          @click="setView(item.key)"
        >
          <el-icon><component :is="item.icon" /></el-icon>
          <span>{{ item.label }}</span>
        </button>
      </nav>

      <div class="sync-panel">
        <div class="sync-pulse" />
        <div>
          <strong>OPENCLAW 在线</strong>
          <span>最后同步 8 分钟前</span>
        </div>
      </div>
    </aside>

    <main class="workspace">
      <header class="topbar">
        <div>
          <p class="eyebrow">个人 AI 管理平台</p>
          <h1>{{ navItems.find((item) => item.key === activeView)?.label }}</h1>
        </div>

        <div class="topbar-actions">
          <el-input v-model="searchText" class="search-input" placeholder="搜索任务、文件、标签" :prefix-icon="Search" clearable />
          <el-button :icon="Upload" type="primary" @click="openUploadDialog">上传</el-button>
          <el-button :icon="Plus" @click="openTaskDialog">新建任务</el-button>
          <el-button data-testid="logout-button" @click="submitLogout">退出</el-button>
        </div>
      </header>

      <el-alert
        v-if="apiError"
        class="runtime-alert"
        :title="apiError"
        type="warning"
        show-icon
        :closable="false"
      />

      <el-alert
        v-else-if="isLoading"
        class="runtime-alert"
        title="正在同步后端数据..."
        type="info"
        show-icon
        :closable="false"
      />

      <section v-if="activeView === 'today'" class="view-grid today-grid">
        <div class="primary-pane">
          <div class="section-heading">
            <div>
              <p class="eyebrow">Focus</p>
              <h2>今天要处理</h2>
            </div>
            <el-tag type="primary">{{ statusCounts.Next + statusCounts.Doing }} 个进行项</el-tag>
          </div>

          <div class="task-stack">
            <button
              v-for="task in tasks.filter((item) => ['Next', 'Doing', 'Inbox'].includes(item.status))"
              :key="task.id"
              class="task-row"
              :class="{ selected: selectedTask?.id === task.id }"
              type="button"
              @click="selectTask(task)"
            >
              <div class="task-status-dot" :class="task.status.toLowerCase()" />
              <div class="row-main">
                <strong>{{ task.title }}</strong>
                <span>{{ task.description }}</span>
              </div>
              <div class="row-meta">
                <el-tag size="small" :type="statusType(task.status)">{{ task.status }}</el-tag>
                <span>{{ task.due }}</span>
              </div>
            </button>
          </div>
        </div>

        <div class="secondary-pane">
          <div class="section-heading">
            <div>
              <p class="eyebrow">Feed</p>
              <h2>OPENCLAW 最新产出</h2>
            </div>
            <el-button text :icon="More">全部</el-button>
          </div>

          <div class="file-feed">
            <button
              v-for="file in recentOpenclawFiles"
              :key="file.id"
              class="file-row"
              type="button"
              @click="selectFile(file); setView('files')"
            >
              <el-icon><Document /></el-icon>
              <div>
                <strong>{{ file.name }}</strong>
                <span>{{ file.path }}</span>
              </div>
              <el-tag size="small" :type="fileStatusType(file.status)">{{ fileStatusLabel(file.status) }}</el-tag>
            </button>
          </div>
        </div>

        <aside class="detail-pane">
          <div class="panel-title">
            <p class="eyebrow">Task Detail</p>
            <h2>{{ selectedTask?.title }}</h2>
          </div>
          <div class="button-line compact-actions">
            <el-button size="small" :icon="Plus" @click="openTaskEditDialog">编辑任务</el-button>
          </div>
          <p class="detail-copy">{{ selectedTask?.description }}</p>
          <el-segmented
            :model-value="selectedTask?.status"
            :options="['Inbox', 'Next', 'Doing', 'Done', 'Archived']"
            @update:model-value="updateTaskStatus($event as TaskStatus)"
          />
          <div class="detail-metrics">
            <div>
              <span>优先级</span>
              <strong>{{ selectedTask?.priority }}</strong>
            </div>
            <div>
              <span>关联文件</span>
              <strong>{{ selectedTask?.files }}</strong>
            </div>
            <div>
              <span>来源</span>
              <strong>{{ selectedTask?.source }}</strong>
            </div>
          </div>
          <div class="linked-list">
            <p class="eyebrow">Linked Files</p>
            <button v-for="file in taskLinkedFiles" :key="file.id" class="mini-row" type="button" @click="selectFile(file); setView('files')">
              <span>{{ file.name }}</span>
              <el-icon><Link /></el-icon>
            </button>
          </div>
        </aside>
      </section>

      <section v-if="activeView === 'tasks'" class="view-grid workbench-grid">
        <aside class="filter-pane">
          <p class="eyebrow">Status</p>
          <button
            v-for="status in ['All', 'Inbox', 'Next', 'Doing', 'Done', 'Archived']"
            :key="status"
            class="filter-row"
            :class="{ active: selectedStatus === status }"
            type="button"
            @click="selectedStatus = status as TaskStatus | 'All'"
          >
            <span>{{ status }}</span>
            <strong>{{ statusCounts[status as TaskStatus | 'All'] }}</strong>
          </button>
        </aside>

        <div class="primary-pane">
          <div class="section-heading">
            <div>
              <p class="eyebrow">Tasks</p>
              <h2>任务列表</h2>
            </div>
            <el-button type="primary" :icon="Plus" @click="openTaskDialog">新建</el-button>
          </div>

          <button
            v-for="task in filteredTasks"
            :key="task.id"
            class="task-row"
            :class="{ selected: selectedTask?.id === task.id }"
            type="button"
            @click="selectTask(task)"
          >
            <div class="task-status-dot" :class="task.status.toLowerCase()" />
            <div class="row-main">
              <strong>{{ task.title }}</strong>
              <span>{{ task.description }}</span>
            </div>
            <div class="row-meta">
              <el-tag size="small" :type="statusType(task.status)">{{ task.status }}</el-tag>
              <span>{{ task.files }} 文件</span>
            </div>
          </button>
        </div>

        <aside class="detail-pane">
          <div class="panel-title">
            <p class="eyebrow">Task</p>
            <h2>{{ selectedTask?.title }}</h2>
          </div>
          <div class="button-line compact-actions">
            <el-button size="small" :icon="Plus" @click="openTaskEditDialog">编辑任务</el-button>
          </div>
          <p class="detail-copy">{{ selectedTask?.description }}</p>
          <el-segmented
            :model-value="selectedTask?.status"
            :options="['Inbox', 'Next', 'Doing', 'Done', 'Archived']"
            @update:model-value="updateTaskStatus($event as TaskStatus)"
          />
          <div class="tag-line">
            <el-tag v-for="tag in selectedTask?.tags" :key="tag">{{ tag }}</el-tag>
          </div>
          <div class="linked-list">
            <p class="eyebrow">关联文件</p>
            <button v-for="file in taskLinkedFiles" :key="file.id" class="mini-row" type="button" @click="selectFile(file); setView('files')">
              <span>{{ file.name }}</span>
              <el-icon><Document /></el-icon>
            </button>
          </div>
        </aside>
      </section>

      <section v-if="activeView === 'files'" class="view-grid workbench-grid">
        <aside class="filter-pane">
          <p class="eyebrow">Folders</p>
          <div class="folder-tree">
            <button class="filter-row active" type="button"><span>/OPENCLAW</span><strong>3</strong></button>
            <button class="filter-row" type="button"><span>/Manual</span><strong>2</strong></button>
            <button class="filter-row" type="button"><span>/Archive</span><strong>0</strong></button>
          </div>
          <p class="eyebrow spacing-top">Sources</p>
          <el-checkbox checked>OPENCLAW</el-checkbox>
          <el-checkbox checked>Manual</el-checkbox>
          <el-checkbox>CLI</el-checkbox>
        </aside>

        <div class="primary-pane">
          <div class="section-heading">
            <div>
              <p class="eyebrow">Files</p>
              <h2>文件列表</h2>
            </div>
            <el-button type="primary" :icon="Upload" @click="openUploadDialog">上传文件</el-button>
          </div>

          <button
            v-for="file in filteredFiles"
            :key="file.id"
            class="file-table-row"
            :class="{ selected: selectedFile?.id === file.id }"
            type="button"
            @click="selectFile(file)"
          >
            <el-icon><Files /></el-icon>
            <div class="row-main">
              <strong>{{ file.name }}</strong>
              <span>{{ file.path }}</span>
            </div>
            <span>{{ file.type }}</span>
            <span>{{ file.version }}</span>
            <el-tag size="small" :type="fileStatusType(file.status)">{{ fileStatusLabel(file.status) }}</el-tag>
          </button>
        </div>

        <aside class="detail-pane file-detail">
          <div class="panel-title">
            <p class="eyebrow">File Detail</p>
            <h2>{{ selectedFile?.name }}</h2>
          </div>
          <div class="preview-box">
            <el-icon><Document /></el-icon>
            <strong>{{ selectedFile?.type }} 预览</strong>
            <span>{{ selectedFile?.status === 'processing' ? '内容正在索引，原文件可下载' : selectedFile?.path }}</span>
          </div>
          <div class="button-line">
            <el-button type="primary" :icon="Download" @click="downloadSelectedFile">下载</el-button>
            <el-button :icon="Link" @click="openLinkDialog">关联任务</el-button>
            <el-button @click="openFileEditDialog">重命名/移动</el-button>
            <el-button type="danger" plain @click="deleteSelectedFile">删除</el-button>
          </div>
          <div class="version-list">
            <p class="eyebrow">版本</p>
            <div v-if="!fileVersions.length" class="version-row">
              <span>{{ selectedFile?.version ?? '当前版本' }}</span>
              <el-button text :icon="Download" @click="downloadSelectedFile">下载</el-button>
            </div>
            <div v-for="version in fileVersions" :key="version.id" class="version-row">
              <span>v{{ version.version_no }} · {{ formatBytes(version.size) }}</span>
              <el-button text :icon="Download" @click="downloadVersion(version.id)">下载</el-button>
            </div>
          </div>
          <div class="linked-list">
            <p class="eyebrow">关联任务</p>
            <div v-for="task in fileLinkedTasks" :key="task.id" class="mini-row split-mini-row">
              <button type="button" @click="selectTask(task); setView('tasks')">{{ task.title }}</button>
              <el-button text type="danger" @click="unlinkSelectedFileFromTask(task.id)">取消</el-button>
            </div>
          </div>
        </aside>
      </section>

      <section v-if="activeView === 'search'" class="view-grid search-grid">
        <div class="search-hero">
          <p class="eyebrow">Unified Search</p>
          <h2>搜索文件、任务、标签和正文片段</h2>
          <el-input v-model="searchText" size="large" placeholder="输入关键词，例如 合同、OPENCLAW、部署路径" :prefix-icon="Search" clearable />
        </div>
        <div class="primary-pane">
          <div class="section-heading">
            <h2>搜索结果</h2>
            <el-tag>{{ displayedSearchResults.length }} 条</el-tag>
          </div>
          <el-alert
            v-if="isSearching"
            title="正在搜索..."
            type="info"
            :closable="false"
            show-icon
            class="runtime-alert"
          />
          <button
            v-for="result in displayedSearchResults"
            :key="`${result.type}-${result.id}`"
            class="result-row"
            type="button"
            @click="openSearchResult(result)"
          >
            <el-icon><component :is="result.type === 'task' ? Tickets : Document" /></el-icon>
            <div>
              <strong>{{ result.title }}</strong>
              <span>{{ result.snippet }}</span>
            </div>
            <el-tag size="small">{{ result.type === 'task' ? 'Task' : 'File' }}</el-tag>
          </button>
        </div>
      </section>

      <section v-if="activeView === 'agents'" class="view-grid agent-grid">
        <div class="primary-pane">
          <div class="section-heading">
            <div>
              <p class="eyebrow">Agents</p>
              <h2>接入令牌</h2>
            </div>
            <el-button type="primary" :icon="Plus">创建 Token</el-button>
          </div>
          <div class="agent-token">
            <div>
              <strong>OPENCLAW Mac mini</strong>
              <span>files:write · tasks:write · search:read · links:write</span>
            </div>
            <el-tag type="success">启用</el-tag>
          </div>
          <div class="agent-token">
            <div>
              <strong>CLI Local</strong>
              <span>files:read · files:write · tasks:read</span>
            </div>
            <el-tag>只读偏多</el-tag>
          </div>
        </div>
        <aside class="detail-pane">
          <div class="panel-title">
            <p class="eyebrow">Activity</p>
            <h2>最近调用</h2>
          </div>
          <div class="activity-row"><el-icon><Check /></el-icon><span>上传 openclaw-output-index.md</span><time>8 分钟前</time></div>
          <div class="activity-row"><el-icon><CircleCheck /></el-icon><span>创建任务 task_003</span><time>1 小时前</time></div>
          <div class="activity-row warning"><el-icon><Warning /></el-icon><span>storage-map.csv 正文解析失败</span><time>2 小时前</time></div>
        </aside>
      </section>

      <section v-if="activeView === 'settings'" class="view-grid settings-grid">
        <div class="primary-pane">
          <div class="section-heading">
            <div>
              <p class="eyebrow">Settings</p>
              <h2>系统状态</h2>
            </div>
          </div>
          <div class="settings-row"><span>存储根目录</span><strong>/Users/Shared/NewDay</strong></div>
          <div class="settings-row"><span>数据库</span><strong>SQLite WAL · 正常</strong></div>
          <div class="settings-row"><span>全文索引</span><strong>3 个文件已索引，1 个处理中</strong></div>
          <div class="settings-row"><span>备份</span><strong>今日 03:00 已完成</strong></div>
        </div>
      </section>

      <el-dialog v-model="isTaskDialogOpen" :title="taskDialogMode === 'edit' ? '编辑任务' : '新建任务'" width="520px">
        <el-form label-position="top">
          <el-form-item label="标题">
            <el-input v-model="taskForm.title" placeholder="例如：整理 OPENCLAW 输出资料" />
          </el-form-item>
          <el-form-item label="描述">
            <el-input v-model="taskForm.description" type="textarea" :rows="3" placeholder="任务背景、要处理的资料、下一步动作" />
          </el-form-item>
          <div class="form-grid">
            <el-form-item label="状态">
              <el-select v-model="taskForm.status">
                <el-option label="Inbox" value="Inbox" />
                <el-option label="Next" value="Next" />
                <el-option label="Doing" value="Doing" />
                <el-option label="Done" value="Done" />
                <el-option label="Archived" value="Archived" />
              </el-select>
            </el-form-item>
            <el-form-item label="优先级">
              <el-select v-model="taskForm.priority">
                <el-option label="High" value="High" />
                <el-option label="Medium" value="Medium" />
                <el-option label="Low" value="Low" />
              </el-select>
            </el-form-item>
          </div>
          <el-form-item label="截止时间">
            <el-input v-model="taskForm.due_at" placeholder="可选，例如 2026-06-03T10:00:00Z" />
          </el-form-item>
          <el-form-item label="标签">
            <el-input v-model="taskForm.tags" placeholder="逗号分隔，例如 openclaw,调研" />
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="isTaskDialogOpen = false">取消</el-button>
          <el-button type="primary" :loading="isSubmitting" @click="submitTask">{{ taskDialogMode === 'edit' ? '保存' : '创建' }}</el-button>
        </template>
      </el-dialog>

      <el-dialog v-model="isFileEditDialogOpen" title="重命名 / 移动文件" width="560px">
        <el-form label-position="top">
          <el-form-item label="逻辑路径">
            <el-input v-model="fileEditForm.logicalPath" placeholder="/Manual/Inbox/example.md" />
          </el-form-item>
          <el-form-item label="标签">
            <el-input v-model="fileEditForm.tags" placeholder="逗号分隔，例如 openclaw,report" />
          </el-form-item>
          <el-form-item label="摘要">
            <el-input v-model="fileEditForm.summary" type="textarea" :rows="2" placeholder="可选，方便搜索和识别" />
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="isFileEditDialogOpen = false">取消</el-button>
          <el-button type="primary" :loading="isSubmitting" @click="submitFileEdit">保存</el-button>
        </template>
      </el-dialog>

      <el-dialog v-model="isLinkDialogOpen" title="关联任务" width="480px">
        <el-form label-position="top">
          <el-form-item label="任务">
            <el-select v-model="linkForm.taskId" filterable placeholder="选择任务">
              <el-option v-for="task in tasks.filter((item) => !item.id.startsWith('task_00'))" :key="task.id" :label="task.title" :value="task.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="关系">
            <el-select v-model="linkForm.relationType">
              <el-option label="参考资料" value="reference" />
              <el-option label="任务输入" value="input" />
              <el-option label="任务产出" value="output" />
            </el-select>
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="isLinkDialogOpen = false">取消</el-button>
          <el-button type="primary" :loading="isSubmitting" @click="submitLinkFile">关联</el-button>
        </template>
      </el-dialog>

      <el-dialog v-model="isUploadDialogOpen" title="上传文件" width="560px">
        <el-form label-position="top">
          <el-form-item label="选择文件">
            <input ref="uploadInputRef" class="native-file-input" type="file" @change="handleUploadFileChange" />
            <p v-if="selectedUploadFile" class="form-hint">{{ selectedUploadFile.name }} · {{ formatBytes(selectedUploadFile.size) }}</p>
          </el-form-item>
          <el-form-item label="逻辑路径">
            <el-input v-model="uploadForm.logicalPath" placeholder="/Manual/Inbox/example.md" />
          </el-form-item>
          <div class="form-grid">
            <el-form-item label="来源">
              <el-select v-model="uploadForm.source">
                <el-option label="manual" value="manual" />
                <el-option label="openclaw" value="openclaw" />
                <el-option label="cli" value="cli" />
                <el-option label="mcp" value="mcp" />
              </el-select>
            </el-form-item>
            <el-form-item label="关联任务">
              <el-select v-model="uploadForm.taskId" clearable placeholder="可选">
                <el-option v-for="task in tasks.filter((item) => !item.id.startsWith('task_00'))" :key="task.id" :label="task.title" :value="task.id" />
              </el-select>
            </el-form-item>
          </div>
          <el-form-item label="标签">
            <el-input v-model="uploadForm.tags" placeholder="逗号分隔，例如 openclaw,report" />
          </el-form-item>
          <el-form-item label="摘要">
            <el-input v-model="uploadForm.summary" type="textarea" :rows="2" placeholder="可选，方便搜索和识别" />
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="isUploadDialogOpen = false">取消</el-button>
          <el-button type="primary" :loading="isSubmitting" @click="submitUpload">上传</el-button>
        </template>
      </el-dialog>
    </main>

    <nav class="mobile-tabbar">
      <button v-for="item in navItems.slice(0, 4)" :key="item.key" :class="{ active: activeView === item.key }" type="button" @click="setView(item.key)">
        <el-icon><component :is="item.icon" /></el-icon>
        <span>{{ item.label }}</span>
      </button>
    </nav>
  </div>
</template>
