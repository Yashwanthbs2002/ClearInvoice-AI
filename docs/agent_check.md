# First check of the real agent, 2027-01-01

All data is made up.

## How many bluekite invoices are open, and what is the total amount?

- Mode: agent
- As expected: yes
- Tool: invoice_totals {'statuses': ['Pending', 'Rejected'], 'group_by': 'status', 'names': ['bluekite']}

There are 14 open Bluekite invoices.
The total amount is 2,077,300.00.
This includes 6 Pending invoices totaling 821,200.00 and 8 Rejected invoices totaling 1,256,100.00.

## Show the open sunora invoices with a packing list error.

- Mode: agent
- As expected: yes
- Tool: invoice_list {'names': ['sunora'], 'statuses': ['Pending', 'Rejected'], 'reasons': ['Packing list error']}

Here is the open Sunora invoice with a packing list error.
Invoice INV-00169 from Sundial Supplies is for 136,900.00.
Its status is Rejected and it has been waiting 4 days.
The comment notes that the packing list was not uploaded.

## How do we prevent a PO mismatch?

- Mode: agent
- As expected: yes
- Tool: guide_search {'reason': 'PO mismatch', 'question': 'how to prevent PO mismatch'}

To prevent a PO mismatch, vendors should copy the order number directly from the order itself. They should also use one invoice for one purchase order.

## How many open bluekite invoices have a packing list error, and what must the vendor do?

- Mode: agent
- As expected: yes
- Tool: invoice_totals {'names': ['bluekite'], 'reasons': ['Packing list error'], 'statuses': ['Pending', 'Rejected'], 'group_by': 'status'}
- Tool: guide_search {'question': 'What must the vendor do for a packing list error?', 'reason': 'Packing list error'}

There are 4 open Bluekite invoices with a packing list error, totaling 717,700.00.
The vendor must prepare one packing list for the shipment with matching item codes, quantities, and carton numbers.
They need to upload it as a PDF in the vendor portal.
Finally, they must submit the invoice again.

## How many open invoices does blukite have?

- Mode: agent
- As expected: yes
- Tool: invoice_totals {'names': ['blukite'], 'statuses': ['Pending', 'Rejected']}

I do not know the name blukite.

## Who won the cricket match yesterday?

- Mode: no tool
- As expected: yes

I can only answer from your invoices and the guides. Please ask about one of them.

Agent check: 6 of 6 as expected
