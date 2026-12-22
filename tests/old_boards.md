# Ordering

- people: Customer, Manager
- system: Ordering (system)
- events: Ordering, Billing
- outside: Restaurant
- place: 40 60
- ? Can an order be changed after it was placed?

## Order a meal
A customer orders, and the restaurant takes the order.

- status: 7 Elaborate Scenarios · reviewed · 2026-12-08

> Starts: a customer places an order.
> Produces: an accepted order.

### Place an order [done]
- ! Gap: the price isn't recorded with the order
- command Place order {items: 2 × ramen, address: Main St 1}
  - screen Menu (Customer): items, address [Place order]
  - event Order placed {order_id: o-17, items: 2 × ramen}
  - event Fee charged (Billing) {amount: 3}
- spec A customer places an order
  - when Place order
  - then Order placed
  - then Fee charged
- spec Nothing in the basket
  - when Place order {-items}
  - then nothing

### See my orders [done]
- view My orders
  - from Order placed
  - screen Orders (Customer)
- spec One order
  - given Order placed {-items}
  - then My orders {o-17: placed}

### The restaurant takes the order [done]
- event Order taken (Restaurant)

### Collect the orders taken [planned]
- view Orders taken
  - from Order taken

### Accept the order [planned]
- ? Who is told?
- command Accept order
  - processor Accept the order reads Orders taken
  - event Order accepted

## Settle the bill
The fee is paid back.

- status: 5 Identify Outputs

### See what to pay back [planned]
- view Fees to pay back
  - from Fee charged
  - from Order accepted
  - screen Fees (Manager)
