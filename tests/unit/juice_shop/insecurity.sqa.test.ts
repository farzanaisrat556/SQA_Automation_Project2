/*
 * Unit tests written for this SQA project against the REAL functions in Juice Shop's lib/insecurity.ts.
 * They run inside a Juice Shop source checkout: python scripts/run_unit_tests.py
 * Metadata lines: // @tc ID | scenario | test data | expected result
 */
import { describe, it } from 'node:test'
import assert from 'node:assert/strict'
import * as security from '../../lib/insecurity'

const requestWith = (token?: string): any => ({ headers: token ? { authorization: `Bearer ${token}` } : {}, body: {} })

function fakeResponse () {
  const res: any = { statusCode: 200, body: undefined }
  res.status = (code: number) => { res.statusCode = code; return res }
  res.json = (body: unknown) => { res.body = body; return res }
  return res
}

void describe('insecurity: hashing', () => {
  // @tc TC-UNIT-001 | hash returns the published MD5 digests | "" and "abc" | RFC 1321 values
  void it('TC-UNIT-001 hash matches known MD5 vectors including the empty string', () => {
    assert.equal(security.hash(''), 'd41d8cd98f00b204e9800998ecf8427e')
    assert.equal(security.hash('abc'), '900150983cd24fb0d6963f7d28e17f72')
  })

  // @tc TC-UNIT-002 | hmac is deterministic and input-sensitive | two answers | same in=same out
  void it('TC-UNIT-002 hmac is deterministic, 64 hex characters, and differs for different input', () => {
    assert.equal(security.hmac('answer'), security.hmac('answer'))
    assert.notEqual(security.hmac('answer'), security.hmac('Answer'))
    assert.match(security.hmac(''), /^[0-9a-f]{64}$/)
  })

  // @tc TC-UNIT-003 | non-string input is rejected | undefined | throws TypeError
  void it('TC-UNIT-003 hash throws for a missing value', () => {
    assert.throws(() => security.hash(undefined as unknown as string), TypeError)
  })

  // @tc TC-UNIT-004 | password hashing should be salted | same password twice | digests differ
  void it('TC-UNIT-004 [finding] password hashing should use a per-user salt', () => {
    assert.notEqual(security.hash('same-password'), security.hash('same-password'),
      'Identical passwords give identical digests (unsalted)')
  })
})

void describe('insecurity: string handling', () => {
  // @tc TC-UNIT-005 | poison null byte truncation | with, without and leading %00 | cut at first %00
  void it('TC-UNIT-005 cutOffPoisonNullByte cuts at the first encoded null byte only', () => {
    assert.equal(security.cutOffPoisonNullByte('file.md%00.pdf'), 'file.md')
    assert.equal(security.cutOffPoisonNullByte('plain.pdf'), 'plain.pdf')
    assert.equal(security.cutOffPoisonNullByte('%00x'), '')
    assert.equal(security.cutOffPoisonNullByte('a%00b%00c'), 'a')
  })

  // @tc TC-UNIT-006 | recursive sanitiser | markup with a script element | script removed, text kept
  void it('TC-UNIT-006 sanitizeSecure removes script elements and keeps plain text', () => {
    assert.equal(security.sanitizeSecure('plain text'), 'plain text')
    const cleaned = security.sanitizeSecure('hello<script>1</script>')
    assert.ok(!cleaned.toLowerCase().includes('<script'))
    assert.ok(cleaned.startsWith('hello'))
  })

  // @tc TC-UNIT-007 | filename sanitiser | path separators | removed
  void it('TC-UNIT-007 sanitizeFilename removes path separators', () => {
    const name = security.sanitizeFilename('../folder\\name.png')
    assert.ok(!name.includes('/') && !name.includes('\\'))
  })

  // @tc TC-UNIT-008 | user e-mail header | present, absent, no headers | value or undefined
  void it('TC-UNIT-008 userEmailFrom reads the x-user-email header', () => {
    assert.equal(security.userEmailFrom({ headers: { 'x-user-email': 'a@example.test' } }), 'a@example.test')
    assert.equal(security.userEmailFrom({ headers: {} }), undefined)
    assert.equal(security.userEmailFrom({}), undefined)
  })
})

void describe('insecurity: tokens and roles', () => {
  const user = (role: string, extra: object = {}) =>
    security.authorize({ data: { id: 900001, email: 'unit@example.test', role, ...extra } })

  // @tc TC-UNIT-009 | token round trip | signed payload | verifies and decodes
  void it('TC-UNIT-009 authorize creates a token that verifies and decodes to the same data', () => {
    const token = user('customer')
    assert.equal(security.verify(token), true)
    assert.equal((security.decode(token) as any).data.email, 'unit@example.test')
  })

  // @tc TC-UNIT-010 | altered signature | one changed character | verification false
  void it('TC-UNIT-010 verify rejects a token whose signature was altered', () => {
    const [header, payload, signature] = user('customer').split('.')
    const altered = (signature.startsWith('A') ? 'B' : 'A') + signature.slice(1)
    assert.equal(security.verify(`${header}.${payload}.${altered}`), false)
    assert.equal(security.verify(''), false)
  })

  // @tc TC-UNIT-011 | accounting guard | accounting, customer, no token | next() or 403
  void it('TC-UNIT-011 isAccounting allows only the accounting role', () => {
    let passed = 0
    security.isAccounting()(requestWith(user('accounting')), fakeResponse(), () => { passed++ })
    assert.equal(passed, 1)
    for (const token of [user('customer'), user('admin'), undefined]) {
      const res = fakeResponse()
      security.isAccounting()(requestWith(token), res, () => { passed++ })
      assert.equal(res.statusCode, 403)
    }
    assert.equal(passed, 1)
  })

  // @tc TC-UNIT-012 | deluxe check needs role AND matching deluxe token | 4 combinations | only both = true
  void it('TC-UNIT-012 isDeluxe is true only with the deluxe role and a matching deluxe token', () => {
    const good = security.deluxeToken('unit@example.test')
    assert.ok(security.isDeluxe(requestWith(user('deluxe', { deluxeToken: good }))))
    assert.ok(!security.isDeluxe(requestWith(user('deluxe', { deluxeToken: 'wrong' }))))
    assert.ok(!security.isDeluxe(requestWith(user('customer', { deluxeToken: good }))))
    assert.ok(!security.isDeluxe(requestWith(user('deluxe'))))
  })

  // @tc TC-UNIT-013 | customer check | customer vs admin | true / false
  void it('TC-UNIT-013 isCustomer distinguishes the customer role', () => {
    assert.equal(security.isCustomer(requestWith(user('customer'))), true)
    assert.equal(security.isCustomer(requestWith(user('admin'))), false)
  })

  // @tc TC-UNIT-014 | in-memory session store | put, get, quoted token, unknown | stored user returned
  void it('TC-UNIT-014 authenticatedUsers stores a session and finds it by token or request', () => {
    const token = user('customer')
    const session = { data: { id: 900002 } as any, bid: 7 }
    security.authenticatedUsers.put(token, session)
    assert.equal(security.authenticatedUsers.get(token), session)
    assert.equal(security.authenticatedUsers.get(`"${token}"`), session)
    assert.equal(security.authenticatedUsers.from(requestWith(token)), session)
    assert.equal(security.authenticatedUsers.get('unknown'), undefined)
    assert.equal(security.authenticatedUsers.get(undefined), undefined)
  })

  // @tc TC-UNIT-015 | user id injection | known token, unknown token | id added / 401
  void it('TC-UNIT-015 appendUserId adds the session user id and answers 401 for unknown sessions', () => {
    const token = user('customer')
    security.authenticatedUsers.put(token, { data: { id: 900003 } as any })
    const req = requestWith(token)
    let passed = false
    security.appendUserId()(req, fakeResponse(), () => { passed = true })
    assert.ok(passed)
    assert.equal(req.body.UserId, 900003)

    const res = fakeResponse()
    security.appendUserId()(requestWith('nobody'), res, () => { throw new Error('must not continue') })
    assert.equal(res.statusCode, 401)
  })
})

void describe('insecurity: coupons', () => {
  // @tc TC-UNIT-016 | coupon round trip for the current month | 10 and 99 | same discount
  void it('TC-UNIT-016 a current coupon decodes to its discount at both two-digit boundaries', () => {
    for (const discount of [10, 99]) {
      assert.equal(security.discountFromCoupon(security.generateCoupon(discount)), discount)
    }
  })

  // @tc TC-UNIT-017 | expired coupon | month in the year 2000 | undefined
  void it('TC-UNIT-017 an expired coupon gives no discount', () => {
    const old = security.generateCoupon(50, new Date(2000, 0, 15))
    assert.equal(security.discountFromCoupon(old), undefined)
  })

  // @tc TC-UNIT-018 | invalid coupon inputs | undefined, empty, wrong length, well-formed junk | undefined
  void it('TC-UNIT-018 missing or malformed coupons give no discount', () => {
    for (const value of [undefined, '', 'abc', 'abcde', '0000000000']) {
      assert.equal(security.discountFromCoupon(value), undefined)
    }
  })

  // @tc TC-UNIT-019 | one-digit discount | 5 | no usable coupon (Z85 needs multiples of 4 bytes)
  void it('TC-UNIT-019 a one-digit discount cannot be encoded', () => {
    assert.ok(!security.generateCoupon(5))
  })
})

void describe('insecurity: redirect allow-list', () => {
  // @tc TC-UNIT-020 | allowed and unknown targets | allow-list entry, unrelated URL | true / false
  void it('TC-UNIT-020 isRedirectAllowed accepts listed URLs and rejects unrelated ones', () => {
    assert.equal(security.isRedirectAllowed('https://github.com/juice-shop/juice-shop'), true)
    assert.equal(security.isRedirectAllowed('https://unrelated.example.test/'), false)
    assert.equal(security.isRedirectAllowed(''), false)
  })

  // @tc TC-UNIT-021 | allow-list must compare the whole target | foreign host mentioning an allowed URL | false
  void it('TC-UNIT-021 [finding] a foreign host that merely contains an allowed URL should be rejected', () => {
    const lookalike = 'https://unrelated.example.test/?ref=https://github.com/juice-shop/juice-shop'
    assert.equal(security.isRedirectAllowed(lookalike), false)
  })
})
