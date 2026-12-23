import { NextRequest, NextResponse } from 'next/server'
import { getLibsql } from '@/lib/libsql-client'
import { getCachedAccessToken } from '@/lib/drive-service'

// ============================================================================
// POST /api/drive/delete-file  { fileId }
//
// Moves a Drive file to trash via the Service Account (PATCH trashed=true).
//
// WHY THIS EXISTS:
// The shared drive restricts access to its members only, so petugas CANNOT
// open the Google Drive folder to manage files (e.g. free a PILIHAN slot to
// replace one of their 6 chosen photos). The app itself (Service Account) can
// manage the files — this endpoint lets the petugas delete a file from
// inside the app so the workflow stays usable without Drive membership.
//
// Trashing via PATCH trashed=true keeps the file recoverable in the shared
// drive's trash (a shared-drive Manager can restore it) while immediately
// freeing the slot — /api/drive/folder-files filters trashed=false.
//
// Subrequest budget: 1 settings read + 1 token (cached) + 1 delete = ~3.
// ============================================================================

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
    console.error('[DRIVE-DELETE] readDriveSettings error:', error)
    return null
  }
}

export async function POST(request: NextRequest) {
  try {
    const { fileId } = await request.json()
    if (!fileId || typeof fileId !== 'string' || fileId.length < 10 || /[^a-zA-Z0-9_-]/.test(fileId)) {
      return NextResponse.json({ error: 'fileId tidak valid' }, { status: 400 })
    }

    const settings = await readDriveSettings()
    if (!settings?.driveServiceAccountKey) {
      return NextResponse.json({ error: 'Google Drive belum dikonfigurasi' }, { status: 400 })
    }

    const accessToken = await getCachedAccessToken(
      settings.driveServiceAccountKey,
      settings.driveMode === 'folder' ? (settings.driveAdminEmail ?? undefined) : undefined,
    )

    // =========================================================================
    // PATCH trashed=true — NOT DELETE.
    //
    // WHY: on shared drives where Content Managers are restricted from
    // deleting (a shared-drive admin setting), Google's DELETE endpoint
    // returns a misleading 404 "File not found" — even for files the same
    // token can successfully GET (verified live on the production shared
    // drive: GET → 200, DELETE → 404). The route used to treat 404 as
    // "already deleted — success", so the UI showed the file as deleted
    // while it stayed in the folder forever (PILIHAN slots never freed).
    //
    // PATCH {trashed: true} moves the file to the shared-drive trash and
    // WORKS under the same restriction (verified live: PATCH → 200, and the
    // folder-files listing immediately drops the file because it queries
    // trashed=false). Trashed files free their slot exactly like deleted
    // ones, and a shared-drive Manager can still restore them from trash.
    // =========================================================================
    const resp = await fetch(
      `https://www.googleapis.com/drive/v3/files/${encodeURIComponent(fileId)}?supportsAllDrives=true`,
      {
        method: 'PATCH',
        headers: {
          Authorization: `Bearer ${accessToken}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ trashed: true }),
      },
    )

    // 200/204 = trashed; 404 = already gone (treat as success so the UI refreshes)
    if (resp.status === 200 || resp.status === 204 || resp.status === 404) {
      return NextResponse.json({ success: true, fileId, trashed: true })
    }

    const errText = await resp.text().catch(() => '')
    console.error('[DRIVE-DELETE] HTTP', resp.status, errText.substring(0, 200))
    return NextResponse.json(
      { error: `Gagal menghapus file (HTTP ${resp.status})` },
      { status: 502 },
    )
  } catch (error) {
    console.error('[DRIVE-DELETE] error:', error)
    return NextResponse.json({ error: 'Gagal menghapus file' }, { status: 500 })
  }
}
