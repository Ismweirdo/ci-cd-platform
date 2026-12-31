import test from 'node:test';
import assert from 'node:assert/strict';
test('node environment', () => assert.ok(parseInt(process.versions.node) >= 22));
