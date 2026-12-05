import assert from "node:assert/strict";
import test from "node:test";
import React from "react";
import { act, create, type ReactTestInstance, type ReactTestRenderer } from "react-test-renderer";
import FlyCodePanel, { flyTestState } from "./FlyCodePanel";
import type { CoworkerClient, FlyPatchProposal, FlyRepositoryTest, FlyWorkspaceManifest } from "./client";

const projectId = "00000000-0000-4000-8000-000000000001";
const digest = "a".repeat(64);
const future = "2099-01-01T00:00:00Z";
const manifest: FlyWorkspaceManifest = { project_id: projectId, revision: 1, sha256: digest,
  repository: "acme/demo", branch: "main", commit_sha: "b".repeat(40), files: [] };
const proposal: FlyPatchProposal = {
  id: "00000000-0000-4000-8000-000000000002", state: "unreviewed", summary: "Repair বাংলা arithmetic", base_revision: 1,
  base_manifest_sha256: digest, review_sha256: "c".repeat(64), file_summaries: [{ path: "src/add.py", operation: "update", rationale: "Correct result",
    before_sha256: "d".repeat(64), after_sha256: "e".repeat(64), after_byte_size: 11 }], repair_of_execution_id: null,
  repair_attempt: 0, review: null, created_at: "2026-01-01T00:00:00Z", expires_at: future, applied_revision: null,
  changes: [{ path: "src/add.py", operation: "update", rationale: "Correct result", before_sha256: "d".repeat(64),
    after_sha256: "e".repeat(64), diff: "--- a/src/add.py\n+++ b/src/add.py\n-return a-b\n+return a+b\n" }],
};
const testRun: FlyRepositoryTest = {
  id: "00000000-0000-4000-8000-000000000003", session_id: "00000000-0000-4000-8000-000000000004",
  kind: "repository_test", sequence: 1, source_sha256: "f".repeat(64), source_bytes: 100,
  state: "failed", error_code: null, attempts: 1, created_at: "2026-01-01T00:00:00Z", started_at: null, finished_at: future,
  fly_project_id: projectId, fly_workspace_revision: 1, fly_manifest_sha256: digest, fly_patch_proposal_id: proposal.id,
  result: { exit_code: 1, stdout: "", stderr: "Assertion failed", stdout_sha256: "1".repeat(64), stderr_sha256: "2".repeat(64),
    repository_test: { version: 1, profile: "python_unittest", tests_run: 1, failures: 1, errors: 0, skipped: 0, outcome: "failed" } },
};

function fixture() {
  const calls = { approvals: [] as string[], applies: [] as string[], generations: [] as string[], repairs: [] as string[], tests: [] as string[] };
  const client = {
    flyCodeStatus: async () => ({ generation_enabled: true, repository_execution_enabled: true, automated_repair_enabled: true,
      github_write_enabled: false, max_workspace_files: 12, max_workspace_bytes: 524288, max_patch_files: 8, supported_test_profiles: ["python_unittest"] }),
    flyWorkspace: async (_id?: string, _signal?: AbortSignal) => structuredClone(manifest),
    flyPatchProposals: async () => [structuredClone(proposal)],
    flyPatchProposal: async () => structuredClone(proposal),
    flyRepositoryTests: async () => ({ items: [] as FlyRepositoryTest[] }),
    generateFlyPatch: async (_project: string, _revision: number, _instruction: string, key: string) => {
      calls.generations.push(key); return structuredClone(proposal);
    },
    reviewFlyPatch: async (_project: string, _proposal: string, sha: string) => {
      calls.approvals.push(sha);
      return { ...structuredClone(proposal), review: { decision: "approve" as const, review_sha256: sha, expires_at: future, revoked_at: null } };
    },
    applyFlyPatch: async (_project: string, _proposal: string, sha: string) => {
      calls.applies.push(sha); return { ...structuredClone(manifest), revision: 2, sha256: "3".repeat(64) };
    },
    runFlyRepositoryTests: async (_project: string, _revision: number, key: string) => {
      calls.tests.push(key); return { session_id: testRun.session_id, execution: { ...structuredClone(testRun), state: "prepared" as const } };
    },
    cancelFlyRepositoryTest: async () => ({ ...structuredClone(testRun), state: "cancelled" as const }),
    generateFlyRepair: async (_project: string, _execution: string, key: string) => {
      calls.repairs.push(key); return { ...structuredClone(proposal), id: "00000000-0000-4000-8000-000000000005", repair_attempt: 1, repair_of_execution_id: testRun.id };
    },
  };
  return { calls, client, applied: [] as FlyWorkspaceManifest[], loaded: [] as FlyWorkspaceManifest[], synced: [] as number[] };
}
function button(root: ReactTestInstance, label: string) {
  const found = root.findAllByType("button").find(item => item.children.some(child => child === label));
  assert.ok(found, `Missing ${label} button`);
  return found;
}
function text(tree: ReactTestRenderer) { return JSON.stringify(tree.toJSON()); }
async function click(tree: ReactTestRenderer, label: string) {
  const node = button(tree.root, label);
  assert.equal(Boolean(node.props.disabled), false, `${label} must be enabled`);
  await act(async () => { await node.props.onClick(); });
}
async function mounted(run: (tree: ReactTestRenderer, data: ReturnType<typeof fixture>) => Promise<void>, configure?: (data: ReturnType<typeof fixture>) => void, localChanges = false, parentBusy = false) {
  const data = fixture(); configure?.(data);
  let tree!: ReactTestRenderer;
  try {
    await act(async () => { tree = create(<FlyCodePanel client={data.client as unknown as CoworkerClient} projectId={projectId}
      localChanges={localChanges} parentBusy={parentBusy} editorManifestSha256={digest} syncWorkspace={async current => { data.synced.push(current.revision); return current; }}
      onWorkspaceApplied={value => { data.applied.push(value); }} onWorkspaceLoaded={value => { data.loaded.push(value); }} onBusyChange={() => undefined} />); });
    await run(tree, data);
  } finally { if (tree) await act(async () => tree.unmount()); }
}

test("Fly shows every exact server diff and separates review from private application", async () => {
  await mounted(async (tree, data) => {
    await click(tree, "Review proposal");
    assert.ok(text(tree).includes(proposal.review_sha256));
    assert.ok(text(tree).includes("src/add.py"));
    assert.ok(text(tree).includes("return a+b"));
    assert.equal(button(tree.root, "Approve exact diff").props.disabled, true);
    await act(async () => tree.root.findByProps({ "aria-label": "I reviewed every file diff" }).props.onChange({ target: { checked: true } }));
    await click(tree, "Approve exact diff");
    assert.deepEqual(data.calls.approvals, [proposal.review_sha256]);
    assert.deepEqual(data.calls.applies, []);
    assert.deepEqual(data.applied, []);
    await click(tree, "Apply to Fly workspace");
    assert.deepEqual(data.calls.applies, [proposal.review_sha256]);
    assert.equal(data.applied[0].revision, 2);
  });
});

test("Fly keeps local edits on a stale apply and offers a read-only refresh", async () => {
  await mounted(async (tree, data) => {
    await click(tree, "Review proposal");
    await act(async () => tree.root.findByProps({ "aria-label": "I reviewed every file diff" }).props.onChange({ target: { checked: true } }));
    await click(tree, "Approve exact diff");
    await click(tree, "Apply to Fly workspace");
    assert.ok(text(tree).includes("workspace changed"));
    assert.deepEqual(data.applied, []);
    assert.deepEqual(data.loaded, []);
    await click(tree, "Refresh status");
    assert.deepEqual(data.loaded, []);
  }, data => { data.client.applyFlyPatch = async () => { throw new Error("The workspace changed. Local changes were kept."); }; });
});

test("Fly retries lost-response generation with the original payload key", async () => {
  await mounted(async (tree, data) => {
    await act(async () => tree.root.findByProps({ "aria-label": "Describe repository changes" }).props.onChange({ target: { value: "Repair the arithmetic" } }));
    await click(tree, "Generate proposal");
    await click(tree, "Generate proposal");
    assert.equal(data.calls.generations.length, 2);
    assert.equal(data.calls.generations[0], data.calls.generations[1]);
  }, data => { data.client.generateFlyPatch = async (_p, _r, _i, key) => {
    data.calls.generations.push(key);
    if (data.calls.generations.length === 1) throw new Error("response lost after commit");
    return structuredClone(proposal);
  }; });
});

test("Fly disabled capabilities and unsaved source block new mutations", async () => {
  await mounted(async (tree, data) => {
    assert.equal(button(tree.root, "Sync workspace").props.disabled, true);
    assert.equal(button(tree.root, "Generate proposal").props.disabled, true);
    assert.equal(button(tree.root, "Run repository tests").props.disabled, true);
    assert.equal(button(tree.root, "Load saved workspace").props.disabled, true);
    assert.deepEqual(data.calls.approvals, []);
  }, data => { data.client.flyCodeStatus = async () => ({ generation_enabled: false, repository_execution_enabled: false,
    automated_repair_enabled: false, github_write_enabled: false, max_workspace_files: 12, max_workspace_bytes: 524288, max_patch_files: 8,
    supported_test_profiles: ["python_unittest"] }); }, true);
});

test("Fly blocks panel actions while a parent editor operation is active", async () => {
  await mounted(async (tree, data) => {
    for (const label of ["Refresh status", "Sync workspace", "Load saved workspace", "Review proposal", "Run repository tests"]) {
      const control = button(tree.root, label);
      assert.equal(control.props.disabled, true, `${label} must respect the editor operation`);
      // Queued callbacks must remain guarded even when the browser disables their controls.
      await act(async () => { await control.props.onClick(); });
    }
    assert.deepEqual(data.synced, []);
    assert.deepEqual(data.loaded, []);
    assert.deepEqual(data.calls.tests, []);
    assert.equal(tree.root.findAllByProps({ "aria-label": "Exact patch review" }).length, 0);
  }, undefined, false, true);
});

test("Fly never shows a pass for zero tests even if the response says succeeded", async () => {
  await mounted(async (tree) => {
    assert.ok(text(tree).includes("Unavailable"));
    assert.ok(!text(tree).includes('"Passed"'));
    assert.ok(text(tree).includes(testRun.fly_manifest_sha256));
  }, data => { data.client.flyRepositoryTests = async () => ({ items: [{ ...structuredClone(testRun), state: "succeeded",
    result: { exit_code: 0, repository_test: { version: 1, profile: "python_unittest", tests_run: 0, failures: 0, errors: 0, skipped: 0, outcome: "passed" } } }] }); });
});

test("Fly presents positive framework results and counts as unverified reports", async () => {
  await mounted(async tree => {
    assert.ok(text(tree).includes("Completed — unverified"));
    assert.ok(text(tree).includes("Reported counts: "));
    assert.ok(!text(tree).includes('"Passed"'));
  }, data => { data.client.flyRepositoryTests = async () => ({ items: [{ ...structuredClone(testRun), state: "succeeded",
    result: { exit_code: 0, test_result_verified: false, test_evidence_trust: "untrusted_framework_report",
      repository_test: { version: 1, profile: "python_unittest", tests_run: 2, failures: 0, errors: 0, skipped: 0, outcome: "passed" } } }] }); });
});

test("Fly repair creates a fresh unapproved proposal and exposes diagnostics as data", async () => {
  await mounted(async (tree, data) => {
    await click(tree, "Generate repair proposal");
    assert.equal(data.calls.repairs.length, 1);
    assert.deepEqual(data.calls.approvals, []);
    assert.deepEqual(data.calls.applies, []);
    assert.equal(button(tree.root, "Approve exact diff").props.disabled, true);
    assert.ok(text(tree).includes("Assertion failed"));
    assert.ok(text(tree).includes("2".repeat(64)));
  }, data => { data.client.flyRepositoryTests = async () => ({ items: [structuredClone(testRun)] }); });
});

test("Fly drops old diffs if a refreshed proposal digest changes", async () => {
  await mounted(async (tree, data) => {
    await click(tree, "Review proposal");
    data.client.flyPatchProposals = async () => [{ ...structuredClone(proposal), review_sha256: "9".repeat(64), changes: undefined }];
    await click(tree, "Refresh status");
    assert.equal(tree.root.findByProps({ "aria-label": "I reviewed every file diff" }).props.disabled, true);
    assert.ok(!text(tree).includes("return a+b"));
    assert.deepEqual(data.calls.approvals, []);
  });
});

test("Fly apply replay reports the immutable receipt even when the current workspace advanced", async () => {
  await mounted(async (tree, data) => {
    await click(tree, "Review proposal");
    await act(async () => tree.root.findByProps({ "aria-label": "I reviewed every file diff" }).props.onChange({ target: { checked: true } }));
    await click(tree, "Approve exact diff");
    await click(tree, "Apply to Fly workspace");
    assert.equal(data.applied[0].revision, 3);
    assert.ok(text(tree).includes("Applied at private Fly revision 2"));
    assert.ok(text(tree).includes("Loaded current revision 3"));
    assert.ok(text(tree).includes("4".repeat(64)), "original applied digest remains inspectable");
  }, data => { data.client.applyFlyPatch = async () => ({ ...structuredClone(manifest), revision: 3, sha256: "5".repeat(64),
    application: { proposal_id: proposal.id, review_sha256: proposal.review_sha256, applied_revision: 2, applied_manifest_sha256: "4".repeat(64) } }); });
});

test("Fly lost-response test admission retries once identity and preserves cancellation against stale reads", async () => {
  await mounted(async (tree, data) => {
    await click(tree, "Run repository tests");
    await click(tree, "Run repository tests");
    assert.equal(data.calls.tests.length, 2);
    assert.equal(data.calls.tests[0], data.calls.tests[1]);
    await click(tree, "Cancel tests");
    data.client.flyRepositoryTests = async () => ({ items: [{ ...structuredClone(testRun), state: "prepared" }] });
    await click(tree, "Refresh status");
    assert.ok(text(tree).includes('"Cancelled"'));
    assert.ok(!text(tree).includes('"Queued"'));
  }, data => { data.client.runFlyRepositoryTests = async (_project, _revision, key) => {
    data.calls.tests.push(key);
    if (data.calls.tests.length === 1) throw new Error("response lost after admission");
    return { session_id: testRun.session_id, execution: { ...structuredClone(testRun), state: "prepared" } };
  }; });
});

test("Fly positive framework reports remain unverified and zero tests never display a pass", () => {
  const success = { ...structuredClone(testRun), state: "succeeded" as const, result: { exit_code: 0,
    repository_test: { version: 1, profile: "python_unittest", tests_run: 2, failures: 0, errors: 0, skipped: 0, outcome: "passed" } } };
  assert.equal(flyTestState(success), "Completed — unverified");
  for (const change of [{ tests_run: 0 }, { tests_run: 1.5 }, { skipped: 2 }, { errors: 1 }, { failures: 1 }, { outcome: "incomplete" }, { profile: "node_test" }]) {
    assert.equal(flyTestState({ ...success, result: { ...success.result, repository_test: { ...success.result.repository_test, ...change } } }), "Unavailable");
  }
  assert.equal(flyTestState({ ...success, result: { exit_code: 0 } }), "Unavailable");
  assert.equal(flyTestState({ ...success, result: { ...success.result, exit_code: 1 } }), "Unavailable");
});

test("Fly ignores a generation response after changing the selected project", async () => {
  await mounted(async (tree, data) => {
    let resolve!: (value: FlyPatchProposal) => void;
    data.client.generateFlyPatch = async () => new Promise(value => { resolve = value; });
    await act(async () => tree.root.findByProps({ "aria-label": "Describe repository changes" }).props.onChange({ target: { value: "Repair old project" } }));
    let pending: Promise<void>;
    await act(async () => { pending = button(tree.root, "Generate proposal").props.onClick(); });
    const otherProject = "00000000-0000-4000-8000-000000000099";
    data.client.flyWorkspace = async () => ({ ...manifest, project_id: otherProject });
    data.client.flyPatchProposals = async () => [];
    await act(async () => tree.update(<FlyCodePanel client={data.client as unknown as CoworkerClient} projectId={otherProject} localChanges={false} parentBusy={false}
      editorManifestSha256={digest} syncWorkspace={async value => value} onWorkspaceApplied={() => undefined} onWorkspaceLoaded={() => undefined} onBusyChange={() => undefined} />));
    await act(async () => { resolve(proposal); await pending!; });
    assert.equal(tree.root.findAllByProps({ "aria-label": "Exact patch review" }).length, 0);
    assert.ok(!text(tree).includes("Repair বাংলা arithmetic"));
  });
});
