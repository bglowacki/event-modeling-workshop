# Tool hire

- people: Customer, Clerk
- system: Tool hire (system)
- events: Tool hire

## Hire a tool
A customer hires a tool and brings it back.

- status: 7 Elaborate Scenarios · agreed · 2026-12-28

> Starts: a customer asks for a tool.
> Produces: a tool that is back in the shop.
> Parts: Tool hire.

### Look at the tools [planned]
- command Look at tools {tool: drill}
  - screen Tools (Customer): tool [Look]
  - event Tools viewed {tool: drill}
- spec A customer looks
  - when Look at tools
  - then Tools viewed

### Hire it [planned]
- command Hire tool {hire: h-1 ← a new number, tool: drill, customer: Ann}
  - screen Hire (Customer): tool, customer [Hire]
  - event HireRowInserted {hire: h-1, tool: drill, customer: Ann}
  - event Hire refused {tool: drill, customer: Ann}
- spec The tool is there
  - when Hire tool
  - then HireRowInserted
- spec Somebody else has it
  - given HireRowInserted
  - when Hire tool {customer: Bob}
  - then Hire refused

### See who has what [planned]
- view Tools on hire {hire: h-1, tool: drill, customer: Ann, phone: 555-01}
  - from HireRowInserted
  - screen On hire (Clerk): tool, customer, phone
- spec One is out
  - given HireRowInserted
  - then Tools on hire

### Remind the customer [planned]
- command Send reminder {hire: h-1}
  - processor Remind the customer
  - event Reminder sent {hire: h-1}
- spec A reminder goes out
  - given HireRowInserted
  - when Send reminder
  - then Reminder sent

### Extend the hire [planned]
- command Extend hire {hire: h-1}
  - event Hire extended {hire: h-1}
- spec Three more days
  - given HireRowInserted
  - when Extend hire
  - then Hire extended

### Take it back [planned]
- command Take tool back {hire: h-1}
  - screen On hire (Clerk): [Take back]
  - event Tool returned {hire: h-1}
- spec It comes back
  - given HireRowInserted
  - when Take tool back
  - then Tool returned

### See who has what [planned]
- view Tools on hire
  - from Hire extended
  - from Tool returned
  - screen On hire (Clerk): tool, customer, phone
