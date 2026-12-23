import { NextRequest, NextResponse } from 'next/server'
import { getLibsql } from '@/lib/libsql-client'
import { getCachedAccessToken } from '@/lib/drive-service'

// ============================================================================
// GET /api/drive/health
//
// Reports whether Google Drive links produced by the app are actually
// OPENABLE by the app's users (Super Admin, petugas, editor) — i.e. whether
// link sharing is effective on the destination Drive.
//
// WHY THIS EXISTS:
// Raw links like https://drive.google.com/drive/folders/XXX were returning
// "Can't access item / Switch to an account with access" for everyone,
// including the Super Admin. Root cause: the shared drive has the
// "only shared drive members" restriction (driveMembersOnly=true). The
// Service Account is a member (so the app itself can read/write fine), but
// human accounts are not members, and the restriction makes even
// "anyone with the link" permissions ineffective for non-members.
//
// Only the human organizer of the shared drive can lift the restriction
// (the Service Account is an outside-domain member and gets
// outsideDomainMemberCannotChangeTeamDriveRestrictions when it tries).
// This endpoint surfaces the restriction so the Settings page can show
// the admin exactly what to fix.
//
// Subrequest budget: 1 settings read + 1 token (cached) + 1 drives.get = ~3.
// ============================================================================

interface DriveSettingsRow {
  driveServiceAccountKey: string | null
  driveMode: string | null
  driveSharedDriveId: string | null
  driveFolderId: string | null
}

async function readDriveSettings(): Promise<DriveSettingsRow | null> {
  try {
    const client = getLibsql()
    const res = await client.execute({
      sql: `SELECT driveServiceAccountKey, driveMode, driveSharedDriveId, driveFolderId FROM settings WHERE id = 'main' LIMIT 1`,
      args: [],
    })
    if (res.rows.length === 0) return null
    const row = res.rows[0] as Record<string, unknown>
    return {
      driveServiceAccountKey: (row.driveServiceAccountKey as string | null) ?? null,
      driveMode: (row.driveMode as string | null) ?? null,
      driveSharedDriveId: (row.driveSharedDriveId as string | null) ?? null,
      driveFolderId: (row.driveFolderId as string | null) ?? null,
    }
  } catch (error) {
    console.error('[DRIVE-HEALTH] readDriveSettings error:', error)
    return null
  }
}

export async function GET(request: NextRequest) {
  try {
    const settings = await readDriveSettings()
    if (!settings?.driveServiceAccountKey) {
      return NextResponse.json({
        configured: false,
        mode: settings?.driveMode ?? null,
        linksAccessible: false,
        reason: 'not-configured',
        message: 'Google Drive belum dikonfigurasi di Pengaturan.',
      })
    }

    const mode = settings.driveMode || 'shared'
    if (mode !== 'shared' || !settings.driveSharedDriveId) {
      // Folder mode (My Drive folder shared to the SA): access depends on the
      // human owner's folder sharing settings — cannot be determined via API.
      return NextResponse.json({
        configured: true,
        mode,
        linksAccessible: null, // unknown
        reason: 'folder-mode-undetermined',
        message:
          'Mode "Folder di My Drive": akses link bergantung pada pengaturan berbagi folder milik pemilik akun Google.',
      })
    }

    const accessToken = await getCachedAccessToken(settings.driveServiceAccountKey)
    const resp = await fetch(
      `https://www.googleapis.com/drive/v3/drives/${encodeURIComponent(settings.driveSharedDriveId)}?fields=id,name,restrictions`,
      { headers: { Authorization: `Bearer ${accessToken}` } },
    )
    if (!resp.ok) {
      const errText = await resp.text().catch(() => '')
      console.error('[DRIVE-HEALTH] drives.get HTTP', resp.status, errText.substring(0, 200))
      return NextResponse.json({
        configured: true,
        mode,
        linksAccessible: null,
        reason: 'drive-api-error',
        message: `Gagal membaca pengaturan Shared Drive (HTTP ${resp.status}).`,
      })
    }

    const drive = (await resp.json()) as {
      id?: string
      name?: string
      restrictions?: {
        driveMembersOnly?: boolean
        domainUsersOnly?: boolean
        adminManagedRestrictions?: boolean
      }
    }

    const driveMembersOnly = Boolean(drive.restrictions?.driveMembersOnly)
    const domainUsersOnly = Boolean(drive.restrictions?.domainUsersOnly)

    // Links are freely openable when members-only restriction is OFF.
    // (domainUsersOnly=false is not a blocker for in-domain users; the
    // report includes it so the admin sees the full picture.)
    const linksAccessible = !driveMembersOnly

    return NextResponse.json({
      configured: true,
      mode,
      driveName: drive.name ?? null,
      driveId: drive.id ?? settings.driveSharedDriveId,
      restrictions: {
        driveMembersOnly,
        domainUsersOnly,
        adminManagedRestrictions: Boolean(drive.restrictions?.adminManagedRestrictions),
      },
      linksAccessible,
      reason: driveMembersOnly ? 'members-only' : 'ok',
      message: driveMembersOnly
        ? 'Shared Drive membatasi akses HANYA untuk anggotanya — link Drive tidak bisa dibuka oleh akun lain (termasuk Super Admin & petugas).'
        : 'Link Google Drive dapat dibuka oleh siapa saja yang memiliki tautan.',
    })
  } catch (error) {
    console.error('[DRIVE-HEALTH] error:', error)
    return NextResponse.json(
      { error: 'Gagal memeriksa status Drive', linksAccessible: null },
      { status: 500 },
    )
  }
}
