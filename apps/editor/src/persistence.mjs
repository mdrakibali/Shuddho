export function editorDraftStorageKey(userId) {
  return `rukh-editor-draft:${userId}`;
}

export function readEditorDraft(storage, userId) {
  try {
    const raw = storage.getItem(editorDraftStorageKey(userId));
    if (!raw) return null;
    const value = JSON.parse(raw);
    if (!value || typeof value !== "object" || typeof value.text !== "string") return null;
    return {
      text: value.text,
      openedArtifact: typeof value.openedArtifact === "string" ? value.openedArtifact : "",
      openedArtifactId: typeof value.openedArtifactId === "string" ? value.openedArtifactId : "",
      originConversationId: typeof value.originConversationId === "string" ? value.originConversationId : null,
      originProjectId: typeof value.originProjectId === "string" ? value.originProjectId : null,
      originArtifactId: typeof value.originArtifactId === "string" ? value.originArtifactId : null,
      savedDocumentId: typeof value.savedDocumentId === "string" ? value.savedDocumentId : null,
      savedVersionId: typeof value.savedVersionId === "string" ? value.savedVersionId : null,
      savedSha256: typeof value.savedSha256 === "string" ? value.savedSha256 : null,
      savedDocumentName: typeof value.savedDocumentName === "string" ? value.savedDocumentName : "",
    };
  } catch {
    return null;
  }
}

export function writeEditorDraft(storage, userId, record) {
  if (!record.text.trim()) {
    storage.removeItem(editorDraftStorageKey(userId));
    return;
  }
  storage.setItem(editorDraftStorageKey(userId), JSON.stringify(record));
}

export function clearEditorDraft(storage, userId) {
  storage.removeItem(editorDraftStorageKey(userId));
}

export async function sha256Hex(text, cryptoProvider = globalThis.crypto) {
  if (!cryptoProvider?.subtle) throw new Error("Secure SHA-256 is unavailable in this browser context.");
  const digest = await cryptoProvider.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, "0")).join("");
}

export async function persistEditorCopy(client, text, filename, attempt, cryptoProvider = globalThis.crypto) {
  if (!text.trim()) throw new Error("Add text to the editor before saving.");
  const digest = await sha256Hex(text, cryptoProvider);
  const before = await client.workspaceManifest();
  const existing = before.documents.find(item => item.name === filename && item.sha256 === digest && item.available && item.version_id);
  if (existing) return { documentId: existing.document_id, versionId: existing.version_id, sha256: digest, name: existing.name };

  if (!attempt.uploaded) {
    attempt.uploaded = await client.upload(new File([text], filename, { type: "text/plain" }), attempt.uploadKey);
  }
  const uploaded = attempt.uploaded;
  if (!uploaded) throw new Error("The upload did not return a workspace document record.");

  const after = await client.workspaceManifest();
  const manifestRecord = after.documents.find(item => item.document_id === uploaded.id && item.available && item.sha256 === digest
    && item.version_id && item.version_id === uploaded.version_id);
  if (!manifestRecord) {
    throw new Error("The upload was accepted but its workspace persistence could not be verified. Retry verification before uploading another copy.");
  }
  return {
    documentId: uploaded.id,
    versionId: manifestRecord.version_id,
    sha256: digest,
    name: manifestRecord.name,
  };
}

/** Verify the exact saved bytes and version again; a prior successful save is not authority. */
export async function verifyEditorCopy(client, saved, text, cryptoProvider = globalThis.crypto) {
  const digest = await sha256Hex(text, cryptoProvider);
  const current = await client.document(saved.documentId);
  if (current.state !== "uploaded" || current.sha256 !== digest || saved.sha256 !== digest
      || !current.version_id || (saved.versionId && current.version_id !== saved.versionId)
      || current.byte_size !== new TextEncoder().encode(text).byteLength) {
    throw new Error("The saved document version changed or is no longer available. Review it before sending.");
  }
  return { documentId: current.id, versionId: current.version_id, sha256: digest, name: current.filename };
}

export function editorOperationStorageKey(userId, kind) {
  return `rukh-editor-operation:${userId}:${kind}`;
}

export function readEditorOperation(storage, userId, kind, fingerprint) {
  const raw = storage.getItem(editorOperationStorageKey(userId, kind));
  if (!raw) return null;
  let value;
  try { value = JSON.parse(raw); } catch { return null; }
  if (!value || value.fingerprint !== fingerprint || typeof value.uploadKey !== "string") return null;
  if (kind === "handoff" && (typeof value.createKey !== "string" || typeof value.messageKey !== "string")) return null;
  return value;
}

export function writeEditorOperation(storage, userId, kind, attempt) {
  storage.setItem(editorOperationStorageKey(userId, kind), JSON.stringify(attempt));
}

export function clearEditorOperations(storage, userId) {
  for (const kind of ["save", "handoff"]) storage.removeItem(editorOperationStorageKey(userId, kind));
}
