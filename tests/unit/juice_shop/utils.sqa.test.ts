/*
 * Unit tests written for this SQA project against the REAL functions in Juice Shop's lib/utils.ts.
 * Metadata lines: // @tc ID | scenario | test data | expected result
 */
import { describe, it } from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import * as utils from '../../lib/utils'

const challenge = (disabledEnv: string | null): any => ({ disabledEnv })
const environment = (docker: boolean, heroku: boolean, windows: boolean) => ({
  isDocker: () => docker, isHeroku: () => heroku, isWindows: () => windows
})

void describe('utils: text helpers', () => {
  // @tc TC-UNIT-022 | surrounding quotes | quoted, half quoted, empty | only matching pair removed
  void it('TC-UNIT-022 unquote removes only a matching pair of double quotes', () => {
    assert.equal(utils.unquote('"abc"'), 'abc')
    assert.equal(utils.unquote('"abc'), '"abc')
    assert.equal(utils.unquote('abc'), 'abc')
    assert.equal(utils.unquote(''), '')
  })

  // @tc TC-UNIT-023 | truncation boundaries | length equal, longer, with newlines | documented current behaviour
  void it('TC-UNIT-023 trunc keeps short text, strips newlines and marks long text with dots', () => {
    assert.equal(utils.trunc('abc', 3), 'abc')
    assert.equal(utils.trunc('a\r\nb\nc', 3), 'abc')
    assert.equal(utils.trunc('abcdef', 4), 'abc...')
  })

  // @tc TC-UNIT-024 | truncated text should respect the limit | 10 characters, limit 4 | length <= 4
  void it('TC-UNIT-024 [finding] trunc output should not be longer than the requested limit', () => {
    assert.ok(utils.trunc('abcdefghij', 4).length <= 4, `got ${utils.trunc('abcdefghij', 4)}`)
  })

  // @tc TC-UNIT-025 | month-year code | first and last month | JAN26, DEC99
  void it('TC-UNIT-025 toMMMYY formats the first and last month of a year', () => {
    assert.equal(utils.toMMMYY(new Date(2026, 0, 1)), 'JAN26')
    assert.equal(utils.toMMMYY(new Date(2099, 11, 31)), 'DEC99')
  })

  // @tc TC-UNIT-026 | ISO date padding | single digit day and month, leap day | zero padded
  void it('TC-UNIT-026 toISO8601 pads day and month, including a leap day', () => {
    assert.equal(utils.toISO8601(new Date(2026, 0, 5)), '2026-01-05')
    assert.equal(utils.toISO8601(new Date(2028, 1, 29)), '2028-02-29')
  })

  // @tc TC-UNIT-027 | file name from URL | encoded name with query | decoded name only
  void it('TC-UNIT-027 extractFilename decodes the name and drops the query string', () => {
    assert.equal(utils.extractFilename('http://host/a/my%20file.txt?x=1'), 'my file.txt')
    assert.equal(utils.extractFilename('http://host/folder/'), '')
  })

  // @tc TC-UNIT-028 | random identifier | lengths 0, 1, 16 | exact length, hex only
  void it('TC-UNIT-028 randomHexString returns exactly the requested number of hex characters', () => {
    for (const length of [0, 1, 15, 16]) {
      const value = utils.randomHexString(length)
      assert.equal(value.length, length)
      assert.match(value, /^[0-9a-f]*$/)
    }
  })

  // @tc TC-UNIT-029 | similarity score | identical, too short, disjoint, partial | 1, 0, 0, 0.25
  void it('TC-UNIT-029 diceCoefficient covers identical, short, disjoint and partial strings', () => {
    assert.equal(utils.diceCoefficient('abc', 'abc'), 1)
    assert.equal(utils.diceCoefficient('a', 'ab'), 0)
    assert.equal(utils.diceCoefficient('abcd', 'wxyz'), 0)
    assert.equal(utils.diceCoefficient('night', 'nacht'), 0.25)
  })

  // @tc TC-UNIT-030 | escaped substring search | plain, escaped quote, empty | found / not found
  void it('TC-UNIT-030 containsOrEscaped finds plain and JSON-escaped text', () => {
    assert.equal(utils.containsOrEscaped('say "hi"', '"hi"'), true)
    assert.equal(utils.containsOrEscaped('say \\"hi\\"', '"hi"'), true)
    assert.equal(utils.containsOrEscaped('', 'hi'), false)
  })

  // @tc TC-UNIT-031 | error message extraction | Error, string, number, null | readable text
  void it('TC-UNIT-031 getErrorMessage handles Error objects and other thrown values', () => {
    assert.equal(utils.getErrorMessage(new Error('boom')), 'boom')
    assert.equal(utils.getErrorMessage('text'), 'text')
    assert.equal(utils.getErrorMessage(42), '42')
    assert.equal(utils.getErrorMessage(null), 'null')
  })
})

void describe('utils: request parsing', () => {
  // @tc TC-UNIT-032 | bearer token extraction | valid partitions | token
  void it('TC-UNIT-032 jwtFrom returns the token for the Bearer scheme in any case', () => {
    assert.equal(utils.jwtFrom({ headers: { authorization: 'Bearer abc' } }), 'abc')
    assert.equal(utils.jwtFrom({ headers: { authorization: 'bearer abc' } }), 'abc')
  })

  // @tc TC-UNIT-033 | bearer token extraction | invalid partitions | undefined
  void it('TC-UNIT-033 jwtFrom ignores other schemes, extra parts and missing headers', () => {
    for (const authorization of ['Basic abc', 'Bearer', 'Bearer a b', '', undefined]) {
      assert.equal(utils.jwtFrom({ headers: { authorization } }), undefined)
    }
    assert.equal(utils.jwtFrom({ headers: undefined }), undefined)
  })

  // @tc TC-UNIT-034 | custom JSON parser keeps duplicate keys | quantity twice | two entries in order
  void it('TC-UNIT-034 parseJsonCustom reports duplicate keys in order', () => {
    const entries = utils.parseJsonCustom('{"ProductId":1,"quantity":1,"quantity":2}')
    assert.deepEqual(entries.filter(e => e.key === 'quantity').map(e => e.value), [1, 2])
  })

  // @tc TC-UNIT-035 | malformed JSON should be reported to the caller | missing value and brace | throws
  void it('TC-UNIT-035 [finding] parseJsonCustom should report malformed JSON', () => {
    assert.throws(() => utils.parseJsonCustom('{"a":'),
      undefined, 'Malformed input was accepted silently')
  })
})

void describe('utils: challenge enablement decision table', () => {
  const rows: Array<[string, string | null, any, [boolean, boolean, boolean], boolean, string | null]> = [
    ['R1 no restriction', null, 'enabled', [true, true, true], true, null],
    ['R2 safety mode off', 'Docker', 'disabled', [true, false, false], true, null],
    ['R3 Docker match', 'Docker', 'auto', [true, false, false], false, 'Docker'],
    ['R4 Heroku match', 'Heroku', 'auto', [false, true, false], false, 'Heroku'],
    ['R5 Windows match', 'Windows', 'auto', [false, false, true], false, 'Windows'],
    ['R6 no match, safety on', 'Windows', 'enabled', [false, false, false], false, 'Safety Mode'],
    ['R7 no match, automatic', 'Windows', 'auto', [false, false, false], true, null]
  ]
  // @tc TC-UNIT-036 | decision table of getChallengeEnablementStatus | 7 rules | enabled flag and reason
  for (const [rule, disabledEnv, mode, env, enabled, because] of rows) {
    void it(`TC-UNIT-036 ${rule}`, () => {
      assert.deepEqual(utils.getChallengeEnablementStatus(challenge(disabledEnv), mode, environment(...env)),
        { enabled, disabledBecause: because })
    })
  }
})

void describe('utils: download with an injected (mocked) downloader', () => {
  // @tc TC-UNIT-037 | successful download without network | fake downloader | file written, true
  void it('TC-UNIT-037 downloadToFile writes the data returned by the dependency', async () => {
    const folder = fs.mkdtempSync(path.join(os.tmpdir(), 'sqa-'))
    const target = path.join(folder, 'out.txt')
    try {
      assert.equal(await utils.downloadToFile('http://unused.invalid/x', target, async () => Buffer.from('ok')), true)
      assert.equal(fs.readFileSync(target, 'utf8'), 'ok')
    } finally {
      fs.rmSync(folder, { recursive: true, force: true })
    }
  })

  // @tc TC-UNIT-038 | failing dependency | downloader throws | false and no file
  void it('TC-UNIT-038 downloadToFile returns false and writes nothing when the dependency fails', async () => {
    const target = path.join(os.tmpdir(), `sqa-missing-${Date.now()}.txt`)
    const failing = async (): Promise<Buffer> => { throw new Error('offline') }
    assert.equal(await utils.downloadToFile('http://unused.invalid/x', target, failing), false)
    assert.equal(fs.existsSync(target), false)
  })
})
