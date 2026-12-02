/*
 * Component unit tests of real Juice Shop route handlers. Database models are mocked.
 * Metadata lines: // @tc ID | scenario | test data | expected result
 */
import { describe, it, afterEach, mock } from 'node:test'
import assert from 'node:assert/strict'
import { getDeliveryMethod } from '../../routes/delivery'
import { getAddressById } from '../../routes/address'
import { getPaymentMethods } from '../../routes/payment'
import { applyCoupon } from '../../routes/coupon'
import { searchProducts } from '../../routes/search'
import { changePassword } from '../../routes/changePassword'
import { DeliveryModel } from '../../models/delivery'
import { AddressModel } from '../../models/address'
import { CardModel } from '../../models/card'
import { BasketModel } from '../../models/basket'
import * as models from '../../models/index'
import * as security from '../../lib/insecurity'

/** Calls an Express handler and resolves when it answers or calls next(). */
function call (handler: any, req: any): Promise<{ status: number, body?: any, error?: Error }> {
  return new Promise((resolve) => {
    let status = 200
    const done = (body: unknown) => { resolve({ status, body }) }
    const res: any = { status: (code: number) => { status = code; return res }, json: done, send: done }
    void handler({ headers: {}, body: {}, params: {}, query: {}, connection: { remoteAddress: 'unit' }, __: (s: string) => s, ...req },
      res, (error: Error) => { resolve({ status, error }) })
  })
}

void describe('route handlers', () => {
  afterEach(() => { mock.restoreAll() })

  // @tc TC-UNIT-039 | delivery method lookup | existing row, normal user | normal price, 200
  void it('TC-UNIT-039 getDeliveryMethod returns the standard price to a normal visitor', async () => {
    mock.method(DeliveryModel, 'findOne', async () => ({ id: 1, name: 'X', price: 0.99, deluxePrice: 0.5, eta: 1, icon: 'i' }) as any)
    const out = await call(getDeliveryMethod(), { params: { id: '1' } })
    assert.equal(out.status, 200)
    assert.equal(out.body.data.price, 0.99)
  })

  // @tc TC-UNIT-040 | unknown delivery method | null row | 400
  void it('TC-UNIT-040 getDeliveryMethod answers 400 for an unknown id', async () => {
    mock.method(DeliveryModel, 'findOne', async () => null)
    assert.equal((await call(getDeliveryMethod(), { params: { id: '999' } })).status, 400)
  })

  // @tc TC-UNIT-041 | address ownership filter | request with user id 4 | query filtered by id and owner
  void it('TC-UNIT-041 getAddressById always filters by the owner', async () => {
    const lookup = mock.method(AddressModel, 'findOne', async () => null)
    const out = await call(getAddressById(), { params: { id: '2' }, body: { UserId: 4 } })
    assert.equal(out.status, 400)
    assert.deepEqual((lookup.mock.calls[0].arguments as any[])[0].where, { id: '2', UserId: 4 })
  })

  // @tc TC-UNIT-042 | card masking | one stored card | only last four digits
  void it('TC-UNIT-042 getPaymentMethods masks all but the last four card digits', async () => {
    mock.method(CardModel, 'findAll', async () => [{ UserId: 4, id: 1, fullName: 'N', cardNum: 4111111111111111, expMonth: 1, expYear: 2090 }] as any)
    const out = await call(getPaymentMethods(), { body: { UserId: 4 } })
    assert.equal(out.body.data[0].cardNum, '************1111')
  })

  // @tc TC-UNIT-043 | valid coupon | current 20 % coupon | discount 20 stored
  void it('TC-UNIT-043 applyCoupon stores a valid coupon and returns its discount', async () => {
    const update = mock.fn(async () => {})
    mock.method(BasketModel, 'findByPk', async () => ({ update }) as any)
    const coupon = security.generateCoupon(20)
    const out = await call(applyCoupon(), { params: { id: '1', coupon: encodeURIComponent(coupon) } })
    assert.deepEqual(out.body, { discount: 20 })
    assert.deepEqual((update.mock.calls[0].arguments as any[])[0], { coupon })
  })

  // @tc TC-UNIT-044 | invalid coupon | junk text | 404 Invalid coupon
  void it('TC-UNIT-044 applyCoupon answers 404 for an invalid coupon', async () => {
    mock.method(BasketModel, 'findByPk', async () => ({ update: async () => {} }) as any)
    const out = await call(applyCoupon(), { params: { id: '1', coupon: 'junk' } })
    assert.equal(out.status, 404)
  })

  // @tc TC-UNIT-045 | coupon for missing basket | findByPk null | error
  void it('TC-UNIT-045 applyCoupon raises an error for a missing basket', async () => {
    mock.method(BasketModel, 'findByPk', async () => null)
    const out = await call(applyCoupon(), { params: { id: '404', coupon: 'junk' } })
    assert.match(out.error?.message ?? '', /does not exist/)
  })

  // @tc TC-UNIT-046 | search term length boundary | 199, 200, 201 characters | at most 200 used
  void it('TC-UNIT-046 searchProducts passes at most 200 characters to the query', async () => {
    for (const length of [199, 200, 201]) {
      const query = mock.method(models.sequelize, 'query', async () => [[]] as any)
      await call(searchProducts(), { query: { q: 'z'.repeat(length) } })
      const sql = String((query.mock.calls[0].arguments as any[])[0])
      assert.equal((sql.match(/%(z+)%/) as RegExpMatchArray)[1].length, Math.min(length, 200))
      mock.restoreAll()
    }
  })

  // @tc TC-UNIT-047 | missing or literal "undefined" term | no q, q=undefined | empty criteria
  void it('TC-UNIT-047 searchProducts treats a missing term as an empty search', async () => {
    for (const q of [undefined, 'undefined']) {
      const query = mock.method(models.sequelize, 'query', async () => [[]] as any)
      const out = await call(searchProducts(), { query: { q } })
      assert.ok(String((query.mock.calls[0].arguments as any[])[0]).includes("name LIKE '%%'"))
      assert.deepEqual(out.body, { status: 'success', data: [] })
      mock.restoreAll()
    }
  })

  // @tc TC-UNIT-048 | change password: empty new password | new="" | 401
  void it('TC-UNIT-048 changePassword refuses an empty new password', async () => {
    const out = await call(changePassword(), { query: { new: '', repeat: '' } })
    assert.equal(out.status, 401)
    assert.match(out.body, /cannot be empty/)
  })

  // @tc TC-UNIT-049 | change password: mismatch | new != repeat | 401
  void it('TC-UNIT-049 changePassword refuses a repeat that does not match', async () => {
    const out = await call(changePassword(), { query: { new: 'abcdef', repeat: 'abcdeg' } })
    assert.equal(out.status, 401)
    assert.match(out.body, /do not match/)
  })

  // @tc TC-UNIT-050 | change password without a session | no authorization header | blocked
  void it('TC-UNIT-050 changePassword blocks a request without a token', async () => {
    const out = await call(changePassword(), { query: { new: 'abcdef', repeat: 'abcdef' } })
    assert.match(out.error?.message ?? '', /Blocked/)
  })

  // @tc TC-UNIT-051 | change password: wrong current password | stored hash differs | 401
  void it('TC-UNIT-051 changePassword refuses a wrong current password', async () => {
    const token = security.authorize({ data: { id: 900010 } })
    security.authenticatedUsers.put(token, { data: { id: 900010, password: security.hash('right') } as any })
    const out = await call(changePassword(), {
      query: { current: 'wrong', new: 'abcdef', repeat: 'abcdef' },
      headers: { authorization: `Bearer ${token}` }
    })
    assert.equal(out.status, 401)
    assert.match(out.body, /Current password is not correct/)
  })
})
