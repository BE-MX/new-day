const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000/api/v1'

export interface ApiResponse<T> {
  data: T
  meta: {
    request_id: string
    total?: number
  }
}

export interface ApiTask {
  id: string
  title: string
  description: string
  status: 'Inbox' | 'Next' | 'Doing' | 'Done' | 'Archived'
  priority: 'High' | 'Medium' | 'Low'
  due_at: string | null
  source: string
  tags: string[]
  file_count?: number
  linked_files?: Array<{ id: string; name: string; logical_path: string; relation_type: string }>
}

export interface ApiFile {
  id: string
  logical_path: string
  name: string
  mime_type: string
  size: number
  source: string
  status: 'ready' | 'processing' | 'failed'
  tags: string[]
  linked_tasks?: Array<{ id: string; title: string; status: string; relation_type: string }>
}

export interface ApiFileVersion {
  id: string
  file_id: string
  sha256: string
  storage_path: string
  size: number
  version_no: number
  mime_type: string
  created_by: string
  created_at: string
  note: string
}

export interface CreateTaskPayload {
  title: string
  description: string
  status: ApiTask['status']
  priority: ApiTask['priority']
  due_at?: string | null
  source: 'manual' | 'openclaw' | 'cli' | 'mcp'
  tags: string[]
}

export interface UpdateTaskPayload {
  title?: string
  description?: string
  status?: ApiTask['status']
  priority?: ApiTask['priority']
  due_at?: string | null
  tags?: string[]
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
      ...init?.headers
    },
    ...init
  })

  if (!response.ok) {
    throw new Error(`API request failed: ${response.status}`)
  }

  return response.json() as Promise<T>
}

async function formRequest<T>(path: string, formData: FormData): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: 'POST',
    credentials: 'include',
    body: formData
  })

  if (!response.ok) {
    throw new Error(`API request failed: ${response.status}`)
  }

  return response.json() as Promise<T>
}

export function login(payload: { username: string; password: string }) {
  return request<ApiResponse<{ username: string }>>('/auth/login', {
    method: 'POST',
    body: JSON.stringify(payload)
  })
}

export function logout() {
  return request<ApiResponse<{ ok: boolean }>>('/auth/logout', {
    method: 'POST'
  })
}

export function getMe() {
  return request<ApiResponse<{ type: string; name: string; authenticated?: boolean }>>('/auth/me')
}

export function listTasks() {
  return request<ApiResponse<ApiTask[]>>('/tasks')
}

export function createTask(payload: CreateTaskPayload) {
  return request<ApiResponse<ApiTask>>('/tasks', {
    method: 'POST',
    body: JSON.stringify(payload)
  })
}

export function getTask(taskId: string) {
  return request<ApiResponse<ApiTask>>(`/tasks/${taskId}`)
}

export function updateTaskStatus(taskId: string, status: ApiTask['status']) {
  return updateTask(taskId, { status })
}

export function updateTask(taskId: string, payload: UpdateTaskPayload) {
  return request<ApiResponse<ApiTask>>(`/tasks/${taskId}`, {
    method: 'PATCH',
    body: JSON.stringify(payload)
  })
}

export function listFiles() {
  return request<ApiResponse<ApiFile[]>>('/files')
}

export function getFile(fileId: string) {
  return request<ApiResponse<ApiFile>>(`/files/${fileId}`)
}

export function updateFile(
  fileId: string,
  payload: { logical_path?: string; name?: string; tags?: string[]; summary?: string }
) {
  return request<ApiResponse<ApiFile>>(`/files/${fileId}`, {
    method: 'PATCH',
    body: JSON.stringify(payload)
  })
}

export function deleteFile(fileId: string) {
  return request<ApiResponse<{ deleted: boolean }>>(`/files/${fileId}`, {
    method: 'DELETE'
  })
}

export function linkFileToTask(taskId: string, fileId: string, relationType: 'reference' | 'input' | 'output') {
  return request<ApiResponse<ApiTask>>(`/tasks/${taskId}/files`, {
    method: 'POST',
    body: JSON.stringify({ file_id: fileId, relation_type: relationType })
  })
}

export function unlinkFileFromTask(taskId: string, fileId: string) {
  return request<ApiResponse<ApiTask>>(`/tasks/${taskId}/files/${fileId}`, {
    method: 'DELETE'
  })
}

export function uploadFile(payload: {
  file: File
  logicalPath: string
  source: 'manual' | 'openclaw' | 'cli' | 'mcp'
  taskId?: string
  tags: string[]
  summary?: string
}) {
  const formData = new FormData()
  formData.append('file', payload.file)
  formData.append('logical_path', payload.logicalPath)
  formData.append('source', payload.source)
  if (payload.taskId) formData.append('task_id', payload.taskId)
  formData.append('tags', JSON.stringify(payload.tags))
  if (payload.summary) formData.append('summary', payload.summary)
  return formRequest<ApiResponse<ApiFile>>('/files/upload', formData)
}

export function listFileVersions(fileId: string) {
  return request<ApiResponse<ApiFileVersion[]>>(`/files/${fileId}/versions`)
}

export function fileDownloadUrl(fileId: string) {
  return `${API_BASE_URL}/files/${fileId}/download`
}

export function fileVersionDownloadUrl(fileId: string, versionId: string) {
  return `${API_BASE_URL}/files/${fileId}/versions/${versionId}/download`
}

export function searchAll(query: string) {
  return request<ApiResponse<Array<{ type: 'task' | 'file'; id: string; title: string; snippet: string }>>>(
    `/search?q=${encodeURIComponent(query)}`
  )
}
