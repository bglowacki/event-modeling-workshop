# Order

- people: Customer, Manager
- system: Order (system)
- events: Order (from code)
- outside: Restaurant, Courier
- place: 0 0
- ! Gap: no test covers a refusal, an expiry, a list or a to-do list
- ? Which candidates are business facts: an order placed with an empty basket, a restaurant that never answers?

## Order a meal and have it delivered
A customer orders from a restaurant; the order follows the restaurant's and the courier's progress.

- status: 7 Elaborate Scenarios · extracted · 2023-10-04 · 5143a83

> Starts: a customer creates an order from a restaurant's menu.
> Produces: an order that is accepted, prepared, collected and delivered, or rejected or expired.
> Parts: Order.
> Talks to: Restaurant (takes, prepares or rejects the order) and Courier (takes, delivers or lets expire the shipment).

### Place an order [done]
- command PlaceOrderCommand {restaurantId: r-1, lineItems: 2 × Margherita, deliveryAddress: 12 Mill Lane}
  - screen Orders (Customer): menus, line items, delivery address [Create order]
  - event OrderPlacedEvent {orderId: o-17, restaurantId: r-1, userId: ann, lineItems: 2 × Margherita, deliveryAddress: 12 Mill Lane}
- spec A customer places an order
  - when PlaceOrderCommand
  - then OrderPlacedEvent

### See my orders [done]
- view OrderModel
  - from OrderPlacedEvent
  - screen Orders (Customer): my orders and their state
- spec A placed order is listed as placed
  - given OrderPlacedEvent {only orderId: o-17, userId: ann}
  - then OrderModel {o-17 · PLACED · 2 × Margherita}

### Place the restaurant order [done]
- ! Naming: what waits for the restaurant and courier is kept in the order's process, with no name of its own
- view ??? Orders awaiting a restaurant order
  - from OrderPlacedEvent
  - processor Place the restaurant order calls Restaurant

### Accept the order [done]
- ? Should an order the restaurant took a second time be accepted again, or refused?
- event RestaurantOrderPlacedEvent (Restaurant)
- view ??? Orders the restaurant has taken
  - from RestaurantOrderPlacedEvent
- command AcceptOrderCommand {orderId: o-17}
  - processor Accept the order reads Orders the restaurant has taken
  - event OrderAcceptedEvent {orderId: o-17}
- spec A placed order is accepted
  - given OrderPlacedEvent {only orderId: o-17}
  - when AcceptOrderCommand
  - then OrderAcceptedEvent
- spec An order that was already rejected can't be accepted
  - given OrderPlacedEvent {only orderId: o-17}
  - given OrderRejectedEvent
  - when AcceptOrderCommand
  - then refused: the order is no longer waiting for the restaurant

### Mark the order as prepared [done]
- event RestaurantOrderPreparedEvent (Restaurant)
- view ??? Orders the restaurant has prepared
  - from RestaurantOrderPreparedEvent
- command MarkOrderAsPreparedCommand {orderId: o-17}
  - processor Mark the order as prepared reads Orders the restaurant has prepared
  - event OrderPreparedEvent {orderId: o-17, restaurantId: r-1, lineItems: 2 × Margherita, deliveryAddress: 12 Mill Lane}
- spec An accepted order is marked as prepared
  - given OrderPlacedEvent {only orderId: o-17}
  - given OrderAcceptedEvent
  - when MarkOrderAsPreparedCommand
  - then OrderPreparedEvent

### Create the shipment [done]
- view ??? Prepared orders awaiting a shipment
  - from OrderPreparedEvent
  - processor Create the shipment calls Courier

### Mark the order as collected [done]
- ! Gap: a collected order still shows as prepared; nothing uses the collected state
- event ShipmentAssignedEvent (Courier)
- view ??? Orders a courier has taken
  - from ShipmentAssignedEvent
- command MarkOrderAsCollectedCommand {orderId: o-17}
  - processor Mark the order as collected reads Orders a courier has taken
  - event OrderCollectedEvent {orderId: o-17}
- spec A prepared order is marked as collected
  - given OrderPlacedEvent {only orderId: o-17}
  - given OrderAcceptedEvent
  - given OrderPreparedEvent {only orderId: o-17}
  - when MarkOrderAsCollectedCommand
  - then OrderCollectedEvent

### Mark the order as delivered [done]
- event ShipmentDeliveredEvent (Courier)
- view ??? Orders a courier has delivered
  - from ShipmentDeliveredEvent
- command MarkOrderAsDeliveredCommand {orderId: o-17}
  - processor Mark the order as delivered reads Orders a courier has delivered
  - event OrderDeliveredEvent {orderId: o-17, restaurantId: r-1, lineItems: 2 × Margherita, deliveryAddress: 12 Mill Lane}
- spec A collected order is marked as delivered
  - given OrderPlacedEvent {only orderId: o-17}
  - given OrderAcceptedEvent
  - given OrderPreparedEvent {only orderId: o-17}
  - given OrderCollectedEvent
  - when MarkOrderAsDeliveredCommand
  - then OrderDeliveredEvent

### See my orders [done]
- view OrderModel
  - from OrderAcceptedEvent
  - from OrderPreparedEvent
  - from OrderCollectedEvent
  - from OrderDeliveredEvent
  - screen Orders (Customer): my orders and their state

### Mark the order as paid [in progress]
- ! Gap: an order can be marked as paid, but nothing ever does it
- command MarkOrderAsPayedCommand {orderId: o-17}
  - screen ??? Who records the payment? (Customer)
  - event OrderPayedEvent {orderId: o-17}
- spec A delivered order is marked as paid
  - given OrderPlacedEvent {only orderId: o-17}
  - given OrderAcceptedEvent
  - given OrderPreparedEvent {only orderId: o-17}
  - given OrderCollectedEvent
  - given OrderDeliveredEvent {only orderId: o-17}
  - when MarkOrderAsPayedCommand
  - then OrderPayedEvent

### Reject the order [done]
- ! Gap: a rejected order still shows as placed in the customer's list
- event RestaurantOrderRejectedEvent (Restaurant)
- view ??? Orders the restaurant has rejected
  - from RestaurantOrderRejectedEvent
- command RejectOrderCommand {orderId: o-17}
  - processor Reject the order reads Orders the restaurant has rejected
  - event OrderRejectedEvent {orderId: o-17}
- spec A placed order is rejected
  - given OrderPlacedEvent {only orderId: o-17}
  - when RejectOrderCommand
  - then OrderRejectedEvent

### Mark the order as expired [done]
- event ShipmentExpiredEvent (Courier)
- view ??? Orders whose shipment expired
  - from ShipmentExpiredEvent
- command MarkOrderAsExpiredCommand
  - processor Mark the order as expired reads Orders whose shipment expired
  - event OrderExpiredEvent

### See all orders [in progress]
- ! Gap: the manager's orders page shows nothing yet
- view OrderModel
  - from OrderPayedEvent
  - from OrderExpiredEvent
  - screen "Orders (manager)" (Manager): page says: TODO
