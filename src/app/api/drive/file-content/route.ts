import { NextRequest, NextResponse } from 'next/server'
import { getLibsql } from '@/lib/libsql-client'
import { getCachedAccessToken } from '@/lib/drive-service'

// ============================================================================
// GET /api/drive/file-content?id=XXX[&download=1]
//
// Streams the raw bytes of a Google Drive file through the Worker using the
// Service Account, and returns them to the browser.
//
// WHY THIS EXISTS:
// The Pushakin-Flows shared drive has the "only shared drive members" access
// restriction enabled (driveMembersOnly=true). Only the Drive organizer
// account + the Service Account are members — so every raw Google link
// (drive.google.com/file/d/...) shows "Can't access item" for Super Admins
// and petugas, even though the app itself uploaded the files.
//
// The app CAN read those files (it authenticates as the Service Account, a
// drive member). This route proxies the bytes so anyone inside the app can
// VIEW / DOWNLOAD files without needing Google Drive membership:
//   - <img src="/api/drive/file-content?id=..."> renders photos inline
//   - download=1 forces a browser download with the original filename
//
// Subrequest budget: 1 token (cached) + 1 metadata + 1 media = ~3.
//
// STREAMING: the media bytes are passed straight through (Response body)
// instead of being buffered via arrayBuffer(). Cloudflare Workers can stream
// arbitrarily large responses, but CANNOT buffer >128MB in isolate memory —
// the old arrayBuffer() approach forced a 64MB cap that blocked petugas from
// downloading large video hasil kerja through the app. Streaming removes
// that cap while keeping <img> thumbnails working exactly the same.
// ============================================================================

const MAX_BYTES = 2 * 1024 * 1024 * 1024 // 2 GB sanity cap

interface DriveSettingsRow {
  driveServiceAccountKey: string | null
  driveMode: string | null
  driveAdminEmail: string | null
}

async function readDriveSettings(): Promise<DriveSettingsRow | null> {
  try {
    const client = getLibsql()
    const res = await client.execute({
      sql: `SELECT driveServiceAccountKey, driveMode, driveAdminEmail FROM settings WHERE id = 'main' LIMIT 1`,
      args: [],
    })
    if (res.rows.length === 0) return null
    const row = res.rows[0] as Record<string, unknown>
    return {
      driveServiceAccountKey: (row.driveServiceAccountKey as string | null) ?? null,
      driveMode: (row.driveMode as string | null) ?? null,
      driveAdminEmail: (row.driveAdminEmail as string | null) ?? null,
    }
  } catch (error) {
    console.error('[FILE-CONTENT] readDriveSettings error:', error)
    return null
  }
}

/** ASCII-safe filename for the Content-Disposition header + UTF-8 variant. */
function asciiFallback(name: string): string {
  return name.replace(/[^\x20-\x7E]/g, '_').replace(/["\\]/g, '_') || 'file'
}

export async function GET(request: NextRequest) {
  try {
    const { searchParams } = new URL(request.url)
    const fileId = searchParams.get('id') || searchParams.get('fileId')
    const wantDownload = searchParams.get('download') === '1'

    if (!fileId || fileId.length < 10) {
      return NextResponse.json({ error: 'Parameter id wajib diisi' }, { status: 400 })
    }

    // Reject mock/logical IDs (e.g. "raw-...") — same guard as folder-files.
    if (/[^a-zA-Z0-9_-]/.test(fileId)) {
      return NextResponse.json({ error: 'ID file tidak valid' }, { status: 400 })
    }

    const settings = await readDriveSettings()
    if (!settings?.driveServiceAccountKey) {
      return NextResponse.json({ error: 'Google Drive belum dikonfigurasi' }, { status: 400 })
    }

    const accessToken = await getCachedAccessToken(
      settings.driveServiceAccountKey,
      settings.driveMode === 'folder' ? (settings.driveAdminEmail ?? undefined) : undefined,
    )

    // --- 1. Metadata (name, size, mimeType) for headers + size guard ---
    const metaResp = await fetch(
      `https://www.googleapis.com/drive/v3/files/${encodeURIComponent(fileId)}?fields=name,mimeType,size&supportsAllDrives=true`,
      { headers: { Authorization: `Bearer ${accessToken}` } },
    )
    if (!metaResp.ok) {
      const errText = await metaResp.text().catch(() => '')
      console.error('[FILE-CONTENT] metadata HTTP', metaResp.status, errText.substring(0, 200))
      if (metaResp.status === 404) {
        return NextResponse.json({ error: 'File tidak ditemukan di Drive' }, { status: 404 })
      }
      return NextResponse.json({ error: `Drive API error ${metaResp.status}` }, { status: 502 })
    }
    const meta = (await metaResp.json()) as {
      name?: string
      mimeType?: string
      size?: string
    }

    if (meta.size && Number(meta.size) > MAX_BYTES) {
      return NextResponse.json(
        { error: 'File terlalu besar untuk diunduh via aplikasi (maks 2 GB). Buka via Google Drive.' },
        { status: 413 },
      )
    }

    // --- 2. Raw bytes (alt=media) — STREAMED, never buffered in memory ---
    // Passing mediaResp.body straight into the Response keeps isolate memory
    // flat regardless of file size (the old arrayBuffer() version capped at
    // 64MB because of the 128MB Workers memory limit). Content-Length comes
    // from Drive metadata so browsers show correct download progress.
    const mediaResp = await fetch(
      `https://www.googleapis.com/drive/v3/files/${encodeURIComponent(fileId)}?alt=media&supportsAllDrives=true`,
      { headers: { Authorization: `Bearer ${accessToken}` } },
    )
    if (!mediaResp.ok) {
      console.error('[FILE-CONTENT] media HTTP', mediaResp.status)
      return NextResponse.json({ error: `Gagal mengambil isi file (HTTP ${mediaResp.status})` }, { status: 502 })
    }
    if (!mediaResp.body) {
      return NextResponse.json({ error: 'Respon Drive kosong (tidak ada body)' }, { status: 502 })
    }

    const contentType = mediaResp.headers.get('Content-Type') || meta.mimeType || 'application/octet-stream'
    const originalName = meta.name || fileId
    const fallbackName = asciiFallback(originalName)

    const headers: Record<string, string> = {
      'Content-Type': contentType,
      ...(meta.size ? { 'Content-Length': meta.size } : {}),
      // 1 hour browser cache — content-addressed by Drive file id.
      'Cache-Control': 'private, max-age=3600',
      'Content-Disposition': `${wantDownload ? 'attachment' : 'inline'}; filename="${fallbackName}"; filename*=UTF-8''${encodeURIComponent(originalName)}`,
    }

    // Stream the bytes through — no buffering, no size-related Worker OOM.
    return new Response(mediaResp.body, { status: 200, headers })
  } catch (error) {
    console.error('[FILE-CONTENT] error:', error)
    return NextResponse.json(
      { error: 'Gagal menampilkan isi file' },
      { status: 500 },
    )
  }
}
