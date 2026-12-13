'use client'

import { useState, useCallback } from 'react'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'
import {
  Eye,
  EyeOff,
  Loader2,
  AlertCircle,
  RefreshCw,
  Folder,
  Download,
  FileText,
  Film,
  Music,
  Archive,
  Image as ImageIcon,
  ExternalLink,
} from 'lucide-react'

// ============================================================================
// FolderProofPreview — tampilkan ISI folder Google Drive di dalam aplikasi.
//
// MENGAPA KOMPONEN INI ADA:
// Shared Drive Pushakin-Flows membatasi akses "hanya anggota drive"
// (driveMembersOnly=true). Link Google Drive pada kartu tugas ("Bukti / Link
// Hasil Kerja") tidak bisa dibuka oleh akun manusia — Super Admin sekalipun
// melihat "Can't access item". Aplikasi sendiri bisa membaca file (via
// Service Account, anggota drive), jadi pratinjau ini membuat semua pengguna
// aplikasi tetap bisa MELIHAT & MENGUNDUH isi folder tanpa membuka Google:
//   - daftar file: /api/drive/folder-files (Service Account)
//   - isi file:    /api/drive/file-content (proxy bytes via Service Account)
// ============================================================================

interface FolderFile {
  id: string
  name: string
  mimeType: string
  size?: string
  modifiedTime?: string
}

interface FolderProofPreviewProps {
  /** Full Google Drive folder URL (…/drive/folders/XXX) */
  folderUrl: string
  /** Optional label shown on the toggle button */
  label?: string
  className?: string
}

/** Extract the Drive folder ID from any common folder URL shape. */
export function extractFolderIdFromUrl(url: string): string | null {
  if (!url) return null
  const m = url.match(/\/folders\/([a-zA-Z0-9_-]{15,})/)
  return m ? m[1] : null
}

function isImageMime(mimeType: string): boolean {
  return mimeType.startsWith('image/')
}

function getFileIcon(mimeType: string) {
  if (mimeType.startsWith('image/')) return ImageIcon
  if (mimeType.startsWith('video/')) return Film
  if (mimeType.startsWith('audio/')) return Music
  if (mimeType.includes('pdf') || mimeType.includes('word') || mimeType.includes('document') || mimeType.includes('text')) return FileText
  if (mimeType.includes('zip') || mimeType.includes('compress') || mimeType.includes('rar')) return Archive
  return FileText
}

function formatSize(bytes?: string): string {
  if (!bytes) return ''
  const n = Number(bytes)
  if (!Number.isFinite(n) || n <= 0) return ''
  if (n < 1024) return `${n} B`
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(0)} KB`
  return `${(n / 1024 / 1024).toFixed(1)} MB`
}

export function FolderProofPreview({ folderUrl, label, className }: FolderProofPreviewProps) {
  const [open, setOpen] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [files, setFiles] = useState<FolderFile[] | null>(null)

  const folderId = extractFolderIdFromUrl(folderUrl)

  const loadFiles = useCallback(async () => {
    if (!folderId) return
    setLoading(true)
    setError(null)
    try {
      const res = await fetch(`/api/drive/folder-files?folderId=${encodeURIComponent(folderId)}`, { cache: 'no-store' })
      const data = await res.json()
      if (!res.ok) {
        setError(data?.error || `Gagal memuat isi folder (HTTP ${res.status})`)
        setFiles(null)
      } else {
        setFiles((data.files || []) as FolderFile[])
      }
    } catch {
      setError('Gagal memuat isi folder — coba lagi.')
    } finally {
      setLoading(false)
    }
  }, [folderId])

  const toggleOpen = () => {
    const next = !open
    setOpen(next)
    if (next && files === null && !loading) {
      loadFiles()
    }
  }

  if (!folderId) return null

  const images = (files || []).filter((f) => isImageMime(f.mimeType))
  const others = (files || []).filter((f) => !isImageMime(f.mimeType))

  return (
    <div className={cn('mt-2', className)}>
      <button
        type="button"
        onClick={toggleOpen}
        className={cn(
          'inline-flex items-center gap-1.5 text-xs font-medium rounded-lg px-2.5 py-1.5 border transition-colors',
          open
            ? 'bg-stone-100 border-stone-300 text-stone-700 hover:bg-stone-200'
            : 'bg-white border-stone-300 text-stone-700 hover:bg-stone-50',
        )}
        title={open ? 'Sembunyikan pratinjau' : 'Lihat isi folder di dalam aplikasi (tanpa membuka Google Drive)'}
      >
        {open ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
        {open ? 'Sembunyikan' : 'Lihat di aplikasi'}
        {typeof label === 'string' && label ? ` — ${label}` : ''}
      </button>

      {open && (
        <div className="mt-2.5 rounded-xl border border-stone-200 bg-stone-50 p-3">
          {loading && (
            <div className="flex items-center justify-center gap-2 py-8 text-sm text-stone-500">
              <Loader2 className="w-4 h-4 animate-spin" />
              Memuat isi folder…
            </div>
          )}

          {!loading && error && (
            <div className="flex flex-col items-center justify-center gap-2 py-6 text-center">
              <AlertCircle className="w-5 h-5 text-red-400" />
              <p className="text-xs text-red-600">{error}</p>
              <Button variant="outline" size="sm" className="h-7 text-xs" onClick={loadFiles}>
                <RefreshCw className="w-3 h-3" />
                Coba lagi
              </Button>
            </div>
          )}

          {!loading && !error && files && (
            <div className="space-y-3">
              {files.length === 0 ? (
                <div className="flex flex-col items-center justify-center gap-1.5 py-8 text-center">
                  <Folder className="w-6 h-6 text-stone-300" />
                  <p className="text-xs text-stone-500">Folder kosong — belum ada file.</p>
                </div>
              ) : (
                <>
                  <p className="text-[11px] font-semibold text-stone-500 uppercase tracking-wide">
                    {files.length} file di folder ini
                  </p>

                  {images.length > 0 && (
                    <div className="grid grid-cols-3 sm:grid-cols-4 md:grid-cols-6 gap-2">
                      {images.map((f) => (
                        <a
                          key={f.id}
                          href={`/api/drive/file-content?id=${encodeURIComponent(f.id)}`}
                          target="_blank"
                          rel="noreferrer"
                          className="group relative block aspect-square rounded-lg overflow-hidden border border-stone-200 bg-white"
                          title={`Buka ${f.name}`}
                        >
                          {/* eslint-disable-next-line @next/next/no-img-element */}
                          <img
                            src={`/api/drive/file-content?id=${encodeURIComponent(f.id)}`}
                            alt={f.name}
                            loading="lazy"
                            className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-200"
                          />
                          <span className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-black/70 to-transparent px-1.5 py-1 text-[9px] text-white font-medium truncate opacity-0 group-hover:opacity-100 transition-opacity">
                            {f.name}
                          </span>
                        </a>
                      ))}
                    </div>
                  )}

                  {others.length > 0 && (
                    <ul className="divide-y divide-stone-200 rounded-lg bg-white border border-stone-200">
                      {others.map((f) => {
                        const Icon = getFileIcon(f.mimeType)
                        return (
                          <li key={f.id} className="px-2.5 py-2 flex items-center gap-2.5">
                            <Icon className="w-4 h-4 text-stone-400 flex-shrink-0" />
                            <div className="flex-1 min-w-0">
                              <p className="text-xs font-medium text-stone-700 truncate">{f.name}</p>
                              <p className="text-[10px] text-stone-400">{formatSize(f.size)}</p>
                            </div>
                            <a
                              href={`/api/drive/file-content?id=${encodeURIComponent(f.id)}&download=1`}
                              className="text-stone-400 hover:text-green-700 flex-shrink-0"
                              title="Unduh file"
                            >
                              <Download className="w-3.5 h-3.5" />
                            </a>
                            <a
                              href={`/api/drive/file-content?id=${encodeURIComponent(f.id)}`}
                              target="_blank"
                              rel="noreferrer"
                              className="text-stone-400 hover:text-green-700 flex-shrink-0"
                              title="Buka file"
                            >
                              <ExternalLink className="w-3.5 h-3.5" />
                            </a>
                          </li>
                        )
                      })}
                    </ul>
                  )}

                  <div className="flex items-center justify-between gap-2 pt-0.5">
                    <p className="text-[10px] text-stone-400 leading-relaxed">
                      Pratinjau via aplikasi (Service Account) — tidak perlu akses Google Drive.
                    </p>
                    <Button variant="ghost" size="sm" className="h-6 px-1.5 text-[10px] text-stone-500" onClick={loadFiles}>
                      <RefreshCw className="w-3 h-3" />
                      Muat ulang
                    </Button>
                  </div>
                </>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
