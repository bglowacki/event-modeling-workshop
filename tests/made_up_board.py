#!/usr/bin/env python3
"""A made-up board of 15 boxes, for the tests and to try the page on: ten domains of a shop, a part of the shop that isn't modeled here, and four third parties.
Between them they have everything the Landscape can show: arrows both ways and round both sides, built, planned and mixed, a third party that calls us, ends without
a match, people in one domain or several, one for whom nothing is built yet, and one who calls without a screen. Returns calls
Payments from two places, and Payments takes two commands from it: no outline says which leads to which, so there a walk asks.

    python3 tests/made_up_board.py DIR             the board as a page, as `model.py page` writes it
"""
import pathlib
import subprocess
import sys
import tempfile

low = lambda s: s[0].lower() + s[1:]
head = lambda name, status: f"\n### {name} [{status}]\n"


def does(name, status, person, page, command, event):
    """A person does something on a page."""
    return head(name, status) + f"- command {command}\n  - screen {page} ({person}) [{name}]\n  - event {event}\n"


def shows(name, status, view, events, reader):
    """A view, and who reads it."""
    return head(name, status) + f"- view {view}\n" + "".join(f"  - from {e}\n" for e in events) + f"  - {reader}\n"


def hears(name, status, sender, event, command, ours):
    """Another system's event becomes one of ours."""
    return head(name, status) + f"- event {event} ({sender})\n- view To do: {low(name)}\n  - from {event}\n- command {command}\n  - processor {name} reads \"To do: {low(name)}\"\n  - event {ours}\n"


def asks(name, status, event, system, sender=None, sends=None):
    """An event, ours or another system's, makes us call a system. In another domain the command stands there; what we ask a third party for is one of ours, and `sends` has it with the event it ends with."""
    todo = f"To do: {low(name)}"
    return head(name, status) + (f"- event {event} ({sender})\n" if sender else "") + f"- view {todo}\n  - from {event}\n" + (
        f"- command {sends[0]}\n  - processor {name} reads \"{todo}\" calls {system}\n  - event {sends[1]}\n" if sends else f"  - processor {name} calls {system}\n")


def serves(name, status, caller, command, event):
    """Another system calls us."""
    return head(name, status) + f"- command {command}\n  - caller {caller}: POST /{low(command).replace(' ', '-')}\n  - event {event}\n"


SHOP = {
    "Catalog": ("Buyer", "Price comparison", {
        "Keep the catalog": [
            does("List a product", "done", "Buyer", "Products", "List product", "Product listed"),
            does("Change a price", "done", "Buyer", "Products", "Change price", "Price changed"),
            shows("See the products", "done", "Products on sale", ["Product listed", "Price changed"], "screen Products (Buyer): name, price"),
            shows("Offer the products for comparison", "done", "Products to compare", ["Product listed", "Price changed"], "caller Price comparison: GET /products")]}),
    "Customers": ("Customer", "", {
        "Open an account": [
            does("Register", "done", "Customer", "Account", "Register customer", "Customer registered"),
            does("Change the address", "done", "Customer", "Account", "Change address", "Address changed"),
            shows("See my account", "done", "Account details", ["Customer registered", "Address changed"], "screen Account (Customer): name, address")]}),
    "Messages": ("Clerk", "Orders, Shipping, Customers, Mail provider", {
        "Tell the customer": [
            hears("Confirm the order by mail", "done", "Orders", "Order confirmed", "Write confirmation", "Confirmation written"),
            hears("Say that the parcel is on its way", "done", "Shipping", "Parcel sent", "Write shipping note", "Shipping note written"),
            hears("Say sorry for a lost parcel", "done", "Shipping", "Parcel lost", "Write apology", "Apology written"),
            hears("Welcome a customer", "done", "Customers", "Customer registered", "Write welcome", "Welcome written"),
            asks("Send the mail", "done", "Confirmation written", "Mail provider", sends=("Send mail", "Mail sent")),
            hears("Note a mail that bounced", "done", "Mail provider", "Mail bounced", "Note bounce", "Address found wrong")]}),
    "Orders": ("Customer", "Payments, Stock, Shipping", {
        "Buy something": [
            does("Place an order", "done", "Customer", "Basket", "Place order", "Order placed"),
            asks("Reserve the items", "done", "Order placed", "Stock"),
            hears("Confirm the order", "done", "Payments", "Payment taken", "Confirm order", "Order confirmed"),
            hears("Cancel an unpaid order", "done", "Payments", "Payment failed", "Cancel order", "Order cancelled"),
            hears("Put an item on the waiting list", "in progress", "Stock", "Items ran out", "Put item on waiting list", "Item waiting for stock"),
            shows("See my orders", "done", "My orders", ["Order placed", "Order confirmed", "Order cancelled"], "screen Orders (Customer): order, state")],
        "Follow the parcel": [
            hears("Mark the order as sent", "done", "Shipping", "Parcel sent", "Mark order as sent", "Order sent"),
            hears("Complete the order", "done", "Shipping", "Parcel delivered", "Complete order", "Order completed"),
            shows("Let Support see the orders", "done", "Orders of a customer", ["Order placed", "Order sent", "Order completed"], "caller Support: GET /orders")]}),
    "Payments": ("Accountant, Operator", "Orders, Card processor", {
        "Take a payment": [
            asks("Charge the customer", "done", "Order placed", "Card processor", "Orders", sends=("Charge card", "Charge requested")),
            hears("Record the payment", "done", "Card processor", "Card charged", "Record payment", "Payment taken {order: o-1, amount: 120}"),
            hears("Record a failed payment", "done", "Card processor", "Card declined", "Record failure", "Payment failed"),
            serves("Try a card again", "done", "Operator", "Repeat charge", "Charge repeated"),
            hears("Look into a chargeback", "planned", "Card processor", "Chargeback opened", "Open chargeback", "Chargeback under review")],
        "Give money back": [
            serves("Keep the money ready", "done", "Returns", "Set money aside", "Money set aside"),
            serves("Take a refund request", "planned", "Returns", "Request refund", "Refund requested"),
            asks("Pay the refund", "planned", "Refund requested", "Card processor", sends=("Send refund", "Refund sent"))]}),
    "Reports": ("Manager", "Orders, Payments, Stock", {
        "See how the shop is doing": [
            head("See the orders of a day", "done") + "- event Order placed (Orders)\n- view Orders of a day\n  - from Order placed\n  - screen Dashboard (Manager): orders\n",
            head("See the cancelled orders", "planned") + "- event Order cancelled (Orders)\n- view Cancelled orders\n  - from Order cancelled\n  - screen Dashboard (Manager): orders\n",
            head("See the money of a day", "done") + "- event Payment taken (Payments) {order: o-1, amount: 120, fee: 2}\n- view Money of a day\n  - from Payment taken\n  - screen Dashboard (Manager): income, fees\n",
            head("See what is running out", "planned") + "- event Items reserved (Stock)\n- view Items running out\n  - from Items reserved\n  - screen Dashboard (Manager): items\n"]}),
    "Returns": ("Customer, Clerk", "Orders", {
        "Send something back": [
            head("Know what can come back", "done") + "- event Order completed (Orders)\n- view Orders that can come back\n  - from Order completed\n  - screen Return (Customer): orders\n",
            does("Ask to return an item", "done", "Customer", "Return", "Ask for return", "Return requested"),
            asks("Have the money kept ready", "done", "Return requested", "Payments"),
            does("Take the item back", "planned", "Clerk", "Returned items", "Take item back", "Item came back"),
            asks("Refund the customer", "planned", "Item came back", "Payments")]}),
    "Shipping": ("Packer", "Stock, Carrier", {
        "Send a parcel": [
            hears("Pack the parcel", "done", "Stock", "Items reserved", "Pack parcel", "Parcel packed"),
            asks("Book a pickup", "done", "Parcel packed", "Carrier", sends=("Book pickup", "Pickup booked")),
            hears("Hand the parcel over", "done", "Carrier", "Parcel picked up", "Hand parcel over", "Parcel sent")],
        "Follow a parcel": [
            hears("Record the delivery", "done", "Carrier", "Parcel arrived", "Record delivery", "Parcel delivered"),
            hears("Search for a missing parcel", "in progress", "Carrier", "Parcel not found", "Search parcel", "Parcel went missing")]}),
    "Stock": ("Storekeeper", "Catalog, Orders, Returns, Purchasing", {
        "Reserve items": [
            hears("Make room for a product", "done", "Catalog", "Product listed", "Make room", "Shelf assigned"),
            serves("Reserve the items of an order", "done", "Orders", "Reserve items", "Items reserved\n  - event Items ran out"),
            hears("Release the items", "planned", "Orders", "Order cancelled", "Release items", "Items released"),
            hears("Put a returned item back", "planned", "Returns", "Item came back", "Put item back", "Item back on the shelf")],
        "Fill the shelves": [
            asks("Order more", "planned", "Items ran out", "Purchasing"),
            hears("Expect a delivery", "planned", "Purchasing", "Delivery announced", "Expect delivery", "Delivery expected")]}),
    "Support": ("Agent", "Customers", {
        "Answer a customer": [
            head("Know who is asking", "done") + "- event Customer registered (Customers)\n- view Customers to help\n  - from Customer registered\n  - screen Tickets (Agent): customer\n",
            does("Open a ticket", "done", "Agent", "Tickets", "Open ticket", "Ticket opened"),
            asks("Start a return for a customer", "done", "Ticket opened", "Returns")]}),
}
THIRD_PARTIES = ("Price comparison", "Mail provider", "Card processor", "Carrier")
NOT_MODELED = ("Purchasing",)                                          # a part of the shop without an outline


def outline(name):
    people, outside, workflows = SHOP[name]
    outside = outside.split(", ") if outside else []
    ours, theirs = (", ".join(n for n in outside if (n in THIRD_PARTIES) == third) for third in (False, True))
    top = f"# {name}\n\n- project: Made-up shop\n- people: {people}\n- events: {name}\n" + (f"- outside: {ours}\n" if ours else "") + (f"- third parties: {theirs}\n" if theirs else "")
    return top + "".join(f"\n## {w}\nMade up, to try the board on.\n\n- status: 5 Identify Outputs · reviewed · 2026-12-22\n{''.join(slices)}" for w, slices in workflows.items())


OUTLINES = {name.lower(): outline(name) for name in SHOP}

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    with tempfile.TemporaryDirectory() as d:
        files = [pathlib.Path(d) / f"{name}.md" for name in OUTLINES]
        for f in files:
            f.write_text(OUTLINES[f.stem])
        subprocess.run([sys.executable, str(pathlib.Path(__file__).resolve().parent.parent / "reference" / "model.py"), "page", sys.argv[1], *map(str, files)], check=True)
