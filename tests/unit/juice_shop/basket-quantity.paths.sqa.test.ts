/*
 * PATH TESTING of the real quantity rules in routes/basketItems.ts (function quantityCheck).
 *
 * Source logic:
 *   D1: product row not found?                          -> P1 error
 *   D2: no limit, OR limit >= quantity, OR deluxe user?  -> false -> P2 "only up to N" (400)
 *   D3: stock >= quantity?                              -> true  -> P3 continue; false -> P4 out of stock (400)
 * The database model is replaced with a mock, so no server or database is needed.
 * Metadata lines: // @tc ID | scenario | test data | expected result
 */
import { describe, it, afterEach, mock } from 'node:test'
import assert from 'node:assert/strict'
import { quantityCheckBeforeBasketItemAddition, quantityCheckBeforeBasketItemUpdate } from '../../routes/basketItems'
import { QuantityModel } from '../../models/quantity'
import { BasketItemModel } from '../../models/basketitem'
import * as security from '../../lib/insecurity'

type Outcome = { next: true, error?: Error } | { next: false, status: number, body: any }

function run (middleware: any, req: any): Promise<Outcome> {
  return new Promise((resolve) => {
    let status = 200
    const res: any = {
      status: (code: number) => { status = code; return res },
      json: (body: unknown) => { resolve({ next: false, status, body }) }
    }
    void middleware(req, res, (error?: Error) => { resolve({ next: true, error }) })
  })
}

const request = (quantity: number, token?: string, extra: object = {}): any => ({
  body: { ProductId: 1, quantity },
  params: { id: '5' },
  headers: token ? { authorization: `Bearer ${token}` } : {},
  __: (text: string, values?: Record<string, string>) => values ? text.replace('{{quantity}}', values.quantity) : text,
  ...extra
})

const stock = (quantity: number, limitPerUser: number | null) =>
  mock.method(QuantityModel, 'findOne', async () => ({ quantity, limitPerUser }) as any)

const deluxeToken = () => security.authorize({
  data: { email: 'deluxe@example.test', role: 'deluxe', deluxeToken: security.deluxeToken('deluxe@example.test') }
})

const add = async (quantity: number, token?: string) =>
  await run(quantityCheckBeforeBasketItemAddition(), request(quantity, token))

void describe('quantityCheck paths', () => {
  afterEach(() => { mock.restoreAll() })

  // @tc TC-PATH-001 | P1 product does not exist | findOne returns null | error passed to next
  void it('TC-PATH-001 P1 unknown product is passed to the error handler', async () => {
    mock.method(QuantityModel, 'findOne', async () => null)
    const outcome = await add(1)
    assert.ok(outcome.next)
    assert.match(outcome.error?.message ?? '', /No such product/)
  })

  // @tc TC-PATH-002 | dependency failure | findOne throws | same error passed on
  void it('TC-PATH-002 database failure is propagated', async () => {
    mock.method(QuantityModel, 'findOne', async () => { throw new Error('db down') })
    const outcome = await add(1)
    assert.ok(outcome.next)
    assert.equal(outcome.error?.message, 'db down')
  })

  // @tc TC-PATH-003 | P3 no limit and enough stock | stock 10, quantity 3 | continue
  void it('TC-PATH-003 P3 no limit and enough stock continues', async () => {
    stock(10, null)
    assert.deepEqual(await add(3), { next: true, error: undefined })
  })

  // @tc TC-PATH-004 | stock boundary | stock 10, quantity 9 and 10 | continue
  void it('TC-PATH-004 quantity just below and equal to stock continues', async () => {
    stock(10, null)
    assert.ok((await add(9)).next)
    assert.ok((await add(10)).next)
  })

  // @tc TC-PATH-005 | P4 stock exceeded | stock 10, quantity 11 | 400 out of stock
  void it('TC-PATH-005 P4 one more than stock answers out of stock', async () => {
    stock(10, null)
    const outcome = await add(11)
    assert.ok(!outcome.next)
    assert.equal(outcome.status, 400)
    assert.match(outcome.body.error, /out of stock/)
  })

  // @tc TC-PATH-006 | empty stock | stock 0, quantity 1 | 400
  void it('TC-PATH-006 zero stock rejects a single item', async () => {
    stock(0, null)
    const outcome = await add(1)
    assert.ok(!outcome.next && outcome.status === 400)
  })

  // @tc TC-PATH-007 | limit boundary | limit 5, quantity 4 and 5 | continue
  void it('TC-PATH-007 quantity below and at the per-user limit continues', async () => {
    stock(100, 5)
    assert.ok((await add(4)).next)
    assert.ok((await add(5)).next)
  })

  // @tc TC-PATH-008 | P2 limit exceeded | limit 5, quantity 6 | 400 naming the limit
  void it('TC-PATH-008 P2 one more than the limit answers with the limit', async () => {
    stock(100, 5)
    const outcome = await add(6)
    assert.ok(!outcome.next)
    assert.equal(outcome.status, 400)
    assert.match(outcome.body.error, /up to 5 items/)
  })

  // @tc TC-PATH-009 | deluxe bypass of limit | limit 5, quantity 6, deluxe | continue
  void it('TC-PATH-009 a deluxe member may exceed the per-user limit', async () => {
    stock(100, 5)
    assert.ok((await add(6, deluxeToken())).next)
  })

  // @tc TC-PATH-010 | deluxe cannot exceed stock | stock 3, limit 1, quantity 4 | 400 out of stock
  void it('TC-PATH-010 a deluxe member still cannot exceed stock', async () => {
    stock(3, 1)
    const outcome = await add(4, deluxeToken())
    assert.ok(!outcome.next)
    assert.match(outcome.body.error, /out of stock/)
  })

  // @tc TC-PATH-011 | non-positive quantity | quantity -1 and 0 | rejected
  void it('TC-PATH-011 [finding] zero and negative quantities should be rejected', async () => {
    stock(10, 5)
    for (const quantity of [0, -1]) {
      const outcome = await add(quantity)
      assert.ok(!outcome.next, `quantity ${quantity} was accepted`)
    }
  })

  // @tc TC-PATH-012 | update path: item missing | findOne item null, quantity 2 | error
  void it('TC-PATH-012 updating a missing basket item raises an error', async () => {
    mock.method(BasketItemModel, 'findOne', async () => null)
    const outcome = await run(quantityCheckBeforeBasketItemUpdate(), request(2))
    assert.ok(outcome.next)
    assert.match(outcome.error?.message ?? '', /No such item/)
  })

  // @tc TC-PATH-013 | update path without quantity | body has no quantity | continue without stock check
  void it('TC-PATH-013 an update without quantity skips the stock check', async () => {
    mock.method(BasketItemModel, 'findOne', async () => ({ ProductId: 1 }) as any)
    const lookup = stock(0, null)
    const outcome = await run(quantityCheckBeforeBasketItemUpdate(), request(1, undefined, { body: {} }))
    assert.ok(outcome.next && outcome.error === undefined)
    assert.equal(lookup.mock.callCount(), 0)
  })

  // @tc TC-PATH-014 | update path with quantity | stock 2, update to 3 | 400
  void it('TC-PATH-014 an update above stock is rejected', async () => {
    mock.method(BasketItemModel, 'findOne', async () => ({ ProductId: 1 }) as any)
    stock(2, null)
    const outcome = await run(quantityCheckBeforeBasketItemUpdate(), request(3))
    assert.ok(!outcome.next && outcome.status === 400)
  })
})
