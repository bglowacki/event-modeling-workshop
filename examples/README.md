# Examples

## `order-demo/`

The **Order** domain of [fraktalio/order-demo](https://github.com/fraktalio/order-demo) (Java, Axon; Apache-2.0), a well-known Event Modeling demo: a customer orders from a restaurant, and an order saga follows the Restaurant and Courier models until the order is delivered, rejected or expired. Read at commit `5143a83`. Nothing from that repository is copied here; the model describes it.

- `model.json`: the region's model as `reference/layout.py` reads it (`reference/LAYOUT.md`): one workflow, 25 moments, specs and findings.
- `board.html`: the page the script makes from it. Open it in a browser. Rebuild with
  `python3 reference/layout.py examples/order-demo/model.json --html examples/order-demo/board.html`.

What it shows of the plugin's rules:

- **Translations by the book:** each fact from Restaurant or Courier arrives in its own lane, feeds a to-do list, and a processor sends one command.
- **To-do lists the code doesn't name:** the saga keeps them as its own state, so they are grey `???` views, with one naming note.
- **Findings the code really has:** a command nothing sends (`MarkOrderAsPayedCommand`, with a `???` trigger), rejected orders never shown as rejected, collected orders shown as prepared, a manager page that says TODO.
- **Slice status:** 22 done, 1 in progress, 1 planned.
- **An observation for the smell detector:** `OrderModel` is read by the customer's and the manager's screens.

## Trying the skills on it

Clone `fraktalio/order-demo`, open Claude Code in it with this plugin installed, and run:

```
/inverse-event-modeling order
/inverse-event-modeling order "Order a meal and have it delivered" all
/event-model-smells order
```

The repository has no OpenSpec specs, so every element comes out *code-only*. Compare what you get with `model.json`: the same slices and the findings listed here are what a good run produces.
