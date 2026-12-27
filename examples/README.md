# Examples

## `order-demo/`

Three systems from three repositories, a well-known Event Modeling demo by fraktalio (all Axon, all Apache-2.0): a customer orders from a restaurant, the restaurant prepares the order, and a courier delivers it. Nothing from those repositories is copied here; the models describe them.

| Outline | Read from | Holds |
|---|---|---|
| `order.md` | [order-demo](https://github.com/fraktalio/order-demo) (Java) at `5143a83` | one workflow, 12 slices: an order saga follows the other two until the order is delivered, rejected or expired |
| `restaurant.md` | [restaurant-demo](https://github.com/fraktalio/restaurant-demo) (Kotlin) at `dec6c3e` | two workflows, 12 slices: a restaurant and its menu, and the orders its kitchen prepares |
| `courier.md` | [courier-demo](https://github.com/fraktalio/courier-demo) (Java) at `40215f4` | two workflows, 9 slices: couriers, and the shipments they deliver |

Each is an outline (`reference/OUTLINE.md`) on one timeline, with specs and findings. Try `python3 reference/model.py brief examples/order-demo/order.md`, or `show … "Accept the order"`.

`board.html` is their board as one page; [open it in your browser](https://bglowacki.github.io/event-modeling-workshop/examples/order-demo/board.html#tour). It starts on the Landscape: Order beside the other two, a call to each of the other two, and three events back from each. One of Courier's carries a red `!`, and Order says `! Direct read`: the two ends without a match below. Each box names its people: tap *Manager*, who is on all three, for every screen a manager has. On Order the name is dashed, because the page there still says TODO. For a walk through all three, open Restaurant's timeline, find `RestaurantOrderPreparedEvent` and press `→`: it goes on through Order into Courier, and ends on the screens there, where a manager assigns the shipment. *Focus* puts that walk on one picture. The list beside it, *Try it*, goes through these and more. Above it stands the tour from `tours.md`, three stops on the way from an order to its delivery. Rebuild the page, which takes that along, with
`python3 reference/model.py page examples/order-demo/board.html examples/order-demo/order.md examples/order-demo/restaurant.md examples/order-demo/courier.md`.

### Between the three

`python3 reference/model.py check examples/order-demo/order.md examples/order-demo/restaurant.md examples/order-demo/courier.md` compares both ends of everything that crosses: three events and a call between Order and Restaurant, three events and a call between Order and Courier. Two ends have no match, and both are really in the code:

- **Event nobody sends:** Order waits for `ShipmentExpiredEvent`. Courier declares it, and its README lists it, but nothing ever raises it.
- **Direct read:** the customer's page in Order queries Restaurant's `MenuModel` itself, instead of a view of Order's own that Restaurant's events feed.

`RestaurantOrderRejectedEvent` shows the opposite case: nothing in Restaurant reads it, but Order does, so checked together with Order it isn't reported as unread.

### In `order.md`

What it shows of the plugin's rules:

- **One slice per pattern instance:** *Accept the order* is a whole translation: the restaurant's event in its own lane, the to-do list it feeds, the processor, our command and our event, under one name.
- **A processor that calls another domain:** *Place the restaurant order* and *Create the shipment* send a command that stands in Restaurant's and in Courier's outline. So here the ⚙ only says whom it calls, and the answer comes back as that system's event. Had somebody else run those two, the command would stand here.
- **To-do lists the code doesn't name:** the saga keeps them as its own state, so they are grey `???` views, with one naming note.
- **A refusal:** an order already rejected can't be accepted, and the scenario says why.
- **Findings the code really has:** a command nothing sends (`MarkOrderAsPayedCommand`, with a `???` trigger), rejected orders still shown as placed, collected orders shown as prepared, a manager page that says TODO.
- **Specs from the project's own tests,** and one note for all the scenarios no test covers.
- **Slice status:** 10 done, 2 in progress.
- **Observations for the smell detector:** `OrderModel` is read by the customer's and the manager's screens, and which commands and views have no scenario yet.

### In the other two

- **An outside caller:** Order sends `PlaceRestaurantOrderCommand` and `CreateShipmentCommand`, so it stands over them as their trigger. The same command can also be sent from a page of the system's own, so its slice comes back later in the story.
- **An outcome that gets a column because someone reads it:** a rejected restaurant order (Order reads it), a shipment that couldn't be assigned (the list of shipments does).
- **A decision that reads a view:** Courier decides who gets a shipment from a count kept in `CourierProjection`, which is drawn and raised as a smell.
- **Findings the code really has:** a menu change that nothing sends and that leaves the old dishes on the page, a rejected order that no page of the restaurant shows, couriers who all see every shipment.

## Trying the skills on it

Clone one of the three, `fraktalio/order-demo` say, open Claude Code in it with this plugin installed, and run:

```
/inverse-event-modeling order
/inverse-event-modeling order "Order a meal and have it delivered" all
/event-model-smells order
```

The repositories have no OpenSpec specs, so every element comes out *code-only*. Compare what you get with `order.md`: the same slices and the findings listed here are what a good run produces.
