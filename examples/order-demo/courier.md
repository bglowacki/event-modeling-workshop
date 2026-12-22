# Courier

- project: Food delivery
- people: Courier, Manager
- events: Courier (from code)
- ! Gap: a shipment should be able to expire, but nothing ever makes one expire
- ! Gap: no test covers a list, or a delivery marked by the wrong courier
- ? Which candidates are business facts: a shipment cancelled, a shipment given to another courier?

## Register a courier
A manager registers couriers, and how much each of them can carry at a time.

- status: 7 Elaborate Scenarios · extracted · 2023-10-04 · 40215f4

> Starts: a manager registers a courier.
> Produces: a courier whom shipments can be assigned to.
> Parts: Courier.

### Register a courier [done]
- command CreateCourierCommand {firstName: Vera, lastName: Rossi, maxNumberOfActiveOrders: 1}
  - ! Naming: the limit counts orders, where everything else here says shipments
  - screen Couriers (Manager): first name, last name, max number of active orders [Create]
  - event CourierCreatedEvent {courierId: c-3, firstName: Vera, lastName: Rossi, maxNumberOfActiveOrders: 1}
- spec A manager registers a courier
  - when CreateCourierCommand
  - then CourierCreatedEvent

### See the couriers [done]
- view CourierModel {courierId: c-3, firstName: Vera, lastName: Rossi, maxNumberOfActiveOrders: 1}
  - from CourierCreatedEvent
  - screen Couriers (Manager): id, first name, last name, max number of active orders

## Deliver a shipment
A prepared order becomes a shipment; a manager assigns it to a courier with room for it, who delivers it.

- status: 7 Elaborate Scenarios · extracted · 2023-10-04 · 40215f4

> Starts: Order, or a manager, creates a shipment.
> Produces: a delivered shipment.
> Parts: Courier.
> Talks to: Order (sends the shipment, and hears when it is assigned and delivered).

### Create a shipment [done]
- command CreateShipmentCommand {shipmentId: s-9, address: 12 Mill Lane}
  - caller Order: command bus
  - event ShipmentCreatedEvent {shipmentId: s-9, address: 12 Mill Lane}
- spec A shipment is created
  - when CreateShipmentCommand
  - then ShipmentCreatedEvent

### See the shipments [done]
- view ShipmentModel {shipmentId: s-9, courierId: c-3, state: ASSIGNED, address: 12 Mill Lane}
  - from ShipmentCreatedEvent
  - screen Shipments (Manager): id, courier, status, address

### Choose a courier [done]
- ! Gap: the list doesn't show who has room for another shipment
- view CourierModel
  - from CourierCreatedEvent
  - screen Shipments (Manager): first name

### Assign the shipment [done]
- command AssignShipmentCommand {shipmentId: s-9, courierId: c-3}
  - screen Shipments (Manager): courier [Assign]
  - event ShipmentAssignedEvent {shipmentId: s-9, courierId: c-3}
- spec A courier with room for it gets the shipment
  - given CourierCreatedEvent
  - given ShipmentCreatedEvent
  - when AssignShipmentCommand
  - then ShipmentAssignedEvent
- spec A courier who carries all they can doesn't get another
  - given CourierCreatedEvent
  - given ShipmentAssignedEvent {shipmentId: s-8}
  - given ShipmentCreatedEvent
  - when AssignShipmentCommand
  - then ShipmentNotAssignedEvent
- spec An assigned shipment can't be assigned again
  - given ShipmentCreatedEvent
  - given ShipmentAssignedEvent
  - when AssignShipmentCommand
  - then refused: the shipment is no longer waiting for a courier

### See my shipments [done]
- ! Gap: every courier sees all shipments, and can mark any of them as delivered
- view ShipmentModel
  - from ShipmentCreatedEvent
  - from ShipmentAssignedEvent
  - screen Courier shipments (Courier): id, courier, status, address

### Mark the shipment as delivered [done]
- command MarkShipmentAsDeliveredCommand {shipmentId: s-9, courierId: c-3}
  - screen Courier shipments (Courier) [Mark Delivered]
  - event ShipmentDeliveredEvent {shipmentId: s-9, courierId: c-3}
- spec The courier delivers the shipment
  - given ShipmentCreatedEvent
  - given ShipmentAssignedEvent
  - when MarkShipmentAsDeliveredCommand
  - then ShipmentDeliveredEvent
- spec A shipment nobody was assigned to can't be delivered
  - given ShipmentCreatedEvent
  - when MarkShipmentAsDeliveredCommand
  - then refused: the shipment isn't assigned to this courier

### See the shipments [done]
- view ShipmentModel
  - from ShipmentAssignedEvent
  - from ShipmentDeliveredEvent
  - screen Shipments (Manager): id, courier, status, address

### Keep track of who has room [done]
- ! Smell: assigning reads this count; could two shipments at once both find room?
- view CourierProjection {courierId: c-3, maxNumberOfActiveOrders: 1, numberOfActiveOrders: 0}
  - from CourierCreatedEvent
  - from ShipmentAssignedEvent
  - from ShipmentDeliveredEvent

### Create a shipment [done]
- command CreateShipmentCommand
  - screen Shipments (Manager): city, street [Create]
  - event ShipmentCreatedEvent

### Assign the shipment [done]
- command AssignShipmentCommand
  - screen Shipments (Manager): courier [Assign]
  - event ShipmentNotAssignedEvent {shipmentId: s-9, courierId: c-3}
    - ! Gap: the manager sees no trace of it; the shipment looks as if nobody had tried

### See the shipments [done]
- view ShipmentModel
  - from ShipmentNotAssignedEvent
  - screen Shipments (Manager): id, courier, status, address
