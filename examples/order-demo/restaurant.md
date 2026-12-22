# Restaurant

- project: Food delivery
- people: Customer, Manager
- events: Restaurant (from code)
- ! Gap: no test covers a refusal, a menu that is off, or the lists of menus and orders
- ? Should a manager be able to reject an order, or close a restaurant?
- ? Does anyone use the RSocket API? It offers what the pages do

## Open a restaurant and keep its menu
A manager opens a restaurant with its menu, and decides when that menu can be ordered from.

- status: 7 Elaborate Scenarios · extracted · 2023-10-04 · dec6c3e

> Starts: a manager opens a restaurant.
> Produces: a restaurant whose menu can be ordered from, or is off.
> Parts: Restaurant.
> Talks to: Order (its customers choose from the menus).

### Open a restaurant [done]
- command CreateRestaurantCommand {name: Da Mario, menuItems: Margherita at 9.50}
  - screen Restaurants (Manager): name, menu items [Create]
  - event RestaurantCreatedEvent {restaurantId: r-1, name: Da Mario, menuId: m-1, menuItems: Margherita at 9.50}
- spec A manager opens a restaurant
  - when CreateRestaurantCommand
  - then RestaurantCreatedEvent

### See the restaurants [done]
- view RestaurantModel {restaurantId: r-1, name: Da Mario, menuItems: Margherita at 9.50}
  - from RestaurantCreatedEvent
  - screen Restaurants (Manager): id, name
- spec A new restaurant is listed
  - given RestaurantCreatedEvent
  - then RestaurantModel

### See the menus [done]
- ! Gap: a changed menu gets a new version, but still lists its old items
- view MenuModel {menuId: m-1, menuVersion: 1, restaurantId: r-1, active: true, menuItems: Margherita at 9.50}
  - from RestaurantCreatedEvent
  - screen Menus (Manager): id, menu version, restaurant, menu items, active

### Take the menu off [done]
- command PassivateRestaurantMenuCommand {restaurantId: r-1, menuId: m-1}
  - ! Naming: passivate and activate are technical words; what does a manager call it?
  - screen Menus (Manager) [Passivate]
  - event RestaurantMenuPassivatedEvent {restaurantId: r-1, menuId: m-1}
- spec A menu is taken off
  - given RestaurantCreatedEvent
  - when PassivateRestaurantMenuCommand
  - then RestaurantMenuPassivatedEvent

### Put the menu back on [done]
- command ActivateRestaurantMenuCommand {restaurantId: r-1, menuId: m-1}
  - screen Menus (Manager) [Activate]
  - event RestaurantMenuActivatedEvent {restaurantId: r-1, menuId: m-1}
- spec A menu is put on
  - given RestaurantCreatedEvent
  - when ActivateRestaurantMenuCommand
  - then RestaurantMenuActivatedEvent

### Change the menu [in progress]
- ! Gap: a menu can be changed, but nothing ever does it
- command ChangeRestaurantMenuCommand {restaurantId: r-1, menuItems: Calzone at 11.00}
  - screen ??? Who changes a menu? (Manager)
  - event RestaurantMenuChangedEvent {restaurantId: r-1, menuId: m-1, menuItems: Calzone at 11.00}
- spec New items replace the old ones on the same menu
  - given RestaurantCreatedEvent
  - when ChangeRestaurantMenuCommand
  - then RestaurantMenuChangedEvent

### See the restaurants [done]
- view RestaurantModel
  - from RestaurantMenuChangedEvent
  - screen Restaurants (Manager): id, name

### See the menus [done]
- view MenuModel
  - from RestaurantMenuPassivatedEvent
  - from RestaurantMenuActivatedEvent
  - from RestaurantMenuChangedEvent
  - screen Menus (Manager): id, menu version, restaurant, menu items, active

### Let Order show the menus [done]
- view MenuModel
  - from RestaurantCreatedEvent
  - from RestaurantMenuPassivatedEvent
  - from RestaurantMenuActivatedEvent
  - from RestaurantMenuChangedEvent
  - caller Order: FindAllMenusQuery
    - ! Gap: Order's page reads this view directly, instead of a view of its own

## Prepare an order
An order comes in from Order or from the restaurant's own page; the kitchen prepares it, or the menu turns it down.

- status: 7 Elaborate Scenarios · extracted · 2023-10-04 · dec6c3e

> Starts: Order, or a customer on the restaurant's own page, places an order.
> Produces: an order that is prepared, or rejected because of the menu.
> Parts: Restaurant.
> Talks to: Order (sends the order, and hears whether it was placed, rejected or prepared).

### Take an order [done]
- command PlaceRestaurantOrderCommand {restaurantOrderId: ro-5, restaurantId: r-1, lineItems: 2 × Margherita}
  - caller Order: command bus
  - event RestaurantOrderPlacedEvent {restaurantOrderId: ro-5, restaurantId: r-1, lineItems: 2 × Margherita}
- spec An order for what is on the menu is taken
  - given RestaurantCreatedEvent
  - when PlaceRestaurantOrderCommand
  - then RestaurantOrderPlacedEvent
- spec An order for something that isn't on the menu is rejected
  - given RestaurantCreatedEvent
  - when PlaceRestaurantOrderCommand {lineItems: 1 × Tiramisu}
  - then RestaurantOrderRejectedEvent
- spec An order is rejected while the menu is off
  - given RestaurantCreatedEvent
  - given RestaurantMenuPassivatedEvent
  - when PlaceRestaurantOrderCommand
  - then RestaurantOrderRejectedEvent {reason: Menu is not activated}

### See the orders [done]
- view RestaurantOrderModel {restaurantOrderId: ro-5, state: CREATED, restaurantId: r-1, lineItems: 2 × Margherita}
  - from RestaurantOrderPlacedEvent
  - screen Restaurant orders (Manager): id, state, restaurant, items

### Mark the order as prepared [done]
- command MarkRestaurantOrderAsPreparedCommand {restaurantOrderId: ro-5}
  - screen Restaurant orders (Manager) [Mark Prepared]
  - event RestaurantOrderPreparedEvent {restaurantOrderId: ro-5}
- spec A placed order is marked as prepared
  - given RestaurantOrderPlacedEvent
  - when MarkRestaurantOrderAsPreparedCommand
  - then RestaurantOrderPreparedEvent
- spec An order that is already prepared can't be marked again
  - given RestaurantOrderPlacedEvent
  - given RestaurantOrderPreparedEvent
  - when MarkRestaurantOrderAsPreparedCommand
  - then refused: the order is no longer waiting for the kitchen

### See the orders [done]
- view RestaurantOrderModel
  - from RestaurantOrderPreparedEvent
  - screen Restaurant orders (Manager): id, state, restaurant, items

### Choose a restaurant [done]
- view RestaurantModel
  - from RestaurantCreatedEvent
  - screen "Restaurant orders (customer)" (Customer): restaurant
    - ! Gap: a customer can't choose dishes here; every order is for the same two

### Take an order [done]
- command PlaceRestaurantOrderCommand
  - screen "Restaurant orders (customer)" (Customer): restaurant [Create]
  - event RestaurantOrderRejectedEvent {restaurantOrderId: ro-5, reason: Restaurant order invalid - not on the Menu}
    - ! Gap: a rejected order shows up on none of the restaurant's pages

### See my restaurant orders [done]
- ! Gap: an order that comes from Order doesn't say whose it is
- view RestaurantOrderModel
  - from RestaurantOrderPlacedEvent
  - from RestaurantOrderPreparedEvent
  - screen "Restaurant orders (customer)" (Customer): id, state, restaurant, items
