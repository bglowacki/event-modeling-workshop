# Parking permits

- people: Resident, Clerk
- system: Permits (system)
- events: Permits
- third parties: Residents' register

## Give out parking permits
A resident asks for a parking permit, and a clerk grants or refuses it.

- status: 7 Elaborate Scenarios · agreed · 2026-12-26

> Starts: a resident asks for a permit.
> Produces: a permit that is granted or refused.
> Parts: Permits.
> Talks to: the residents' register, which confirms the address.

### Ask for a permit [planned]
- command Request permit {permit: p-7 ← a new number, name: Ann Lee, address: 3 Mill Lane, car: KR 4711}
  - screen Parking permit (Resident): name, address, car [Ask for it]
  - event Permit requested {permit: p-7, name: Ann Lee, address: 3 Mill Lane, car: KR 4711}
- spec A resident asks for a permit
  - when Request permit
  - then Permit requested
- spec One request at a time
  - given Permit requested
  - when Request permit
  - then refused: there is one already

### See what is open [planned]
- event Address confirmed (Residents' register) {address: 3 Mill Lane}
- view Open requests {permit: p-7, name: Ann Lee, address: 3 Mill Lane, car: KR 4711}
  - from Permit requested
  - from Address confirmed
  - screen Open requests (Clerk): name, address, car [Grant] [Refuse]
- spec A request is open once its address is confirmed
  - given Permit requested
  - given Address confirmed
  - then Open requests

### Grant a permit [planned]
- command Grant permit {permit: p-7}
  - screen Open requests (Clerk): [Grant]
  - event Permit granted {permit: p-7}
- spec The clerk grants a permit
  - given Permit requested
  - when Grant permit
  - then Permit granted

### Refuse a permit [planned]
- command Refuse permit {permit: p-7}
  - screen Open requests (Clerk): [Refuse]
  - event Permit refused {permit: p-7}
- spec The clerk refuses a permit
  - given Permit requested
  - when Refuse permit
  - then Permit refused

### See my permit [planned]
- ? What happens to a permit when she moves away?
- view My permit {permit: p-7, answer: granted ← which of the two has happened}
  - from Permit granted
  - from Permit refused
  - screen My permit (Resident): answer
- spec A granted permit is shown
  - given Permit granted
  - then My permit
- spec A refused permit is shown
  - given Permit refused
  - then My permit {answer: refused}
