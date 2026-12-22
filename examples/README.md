# Examples

## `order-demo/`

The **Order** domain of [fraktalio/order-demo](https://github.com/fraktalio/order-demo) (Java, Axon; Apache-2.0), a well-known Event Modeling demo: a customer orders from a restaurant, and an order saga follows the Restaurant and Courier models until the order is delivered, rejected or expired. Read at commit `5143a83`. Nothing from that repository is copied here; the model describes it.

- `order.md`: the domain's outline (`reference/MODEL.md`): one workflow of 12 slices on one timeline, with specs and findings. Try `python3 reference/model.py brief examples/order-demo/order.md`, or `show … "Accept the order"`.
- `board.html`: the board as one page. Open it in a browser. Rebuild with
  `python3 reference/model.py page examples/order-demo/board.html examples/order-demo/order.md`.

What it shows of the plugin's rules:

- **One slice per pattern instance:** *Accept the order* is a whole translation: the restaurant's event in its own lane, the to-do list it feeds, the processor, our command and our event, under one name.
- **A processor that calls an outside system:** *Place the restaurant order* and *Create the shipment* send a command to another system, so the ⚙ says which one it calls, and the answer comes back as that system's event.
- **To-do lists the code doesn't name:** the saga keeps them as its own state, so they are grey `???` views, with one naming note.
- **A refusal:** an order already rejected can't be accepted, and the scenario says why.
- **Findings the code really has:** a command nothing sends (`MarkOrderAsPayedCommand`, with a `???` trigger), rejected orders still shown as placed, collected orders shown as prepared, a manager page that says TODO.
- **Specs from the project's own tests,** and one note for all the scenarios no test covers.
- **Slice status:** 10 done, 2 in progress.
- **Observations for the smell detector:** `OrderModel` is read by the customer's and the manager's screens, and which commands and views have no scenario yet.

## Trying the skills on it

Clone `fraktalio/order-demo`, open Claude Code in it with this plugin installed, and run:

```
/inverse-event-modeling order
/inverse-event-modeling order "Order a meal and have it delivered" all
/event-model-smells order
```

The repository has no OpenSpec specs, so every element comes out *code-only*. Compare what you get with `order.md`: the same slices and the findings listed here are what a good run produces.
