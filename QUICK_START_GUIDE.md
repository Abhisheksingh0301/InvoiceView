# Quick Start Guide - Discount & Profit Tracking

## New Fields Overview

### Purchase Invoice - What to Enter

```
┌─────────────────────────────────────────────────────────────┐
│                    PURCHASE INVOICE FORM                    │
├─────────────────────────────────────────────────────────────┤
│ Item: LUX Soap                                              │
│ HSN: 3004                                                    │
│ Qty: 100                                                     │
│ Cost Price: 30        ← How much you paid supplier          │
│ MRP: 40               ← Maximum Retail Price                │
│ Discount: 3           ← Fixed discount you'll give customer │
│ Amount: 3000 (100 × 30)                                      │
└─────────────────────────────────────────────────────────────┘
```

### Sale Invoice - What Auto-Populates

```
┌──────────────────────────────────────────────────────────────┐
│                     SALE INVOICE FORM                        │
├──────────────────────────────────────────────────────────────┤
│ Item: LUX Soap (selected from inventory)                    │
│ Available Stock: 100                                         │
│ Qty to Sell: 50                                              │
│ MRP: 40               ← Auto-filled from purchase            │
│ Discount: 3           ← Auto-filled, can be changed          │
│ Selling Price: 37     ← Auto-calculated (40 - 3)            │
│ Amount: 1850 (50 × 37) ← Auto-calculated                     │
└──────────────────────────────────────────────────────────────┘
```

## Example Calculation

### Purchase:
```
Item: LUX Soap (1 piece)
Cost Price:    Rs 30
MRP:           Rs 40
Discount:      Rs 3
Quantity:      100 pieces
─────────────────────
Total Cost:    Rs 3,000 (100 × 30)
```

### Sale:
```
Item: LUX Soap (from purchase above)
Selling Price: Rs 37 (40 - 3)
Quantity:      50 pieces
─────────────────────
Revenue:       Rs 1,850 (50 × 37)
Cost of Goods: Rs 1,500 (50 × 30)
Profit:        Rs 350 (1,850 - 1,500)
Profit %:      18.92%
```

## Profit Report Navigation

### Access Profit Report
1. Click **"Profit Report"** in the navigation menu
2. (Optional) Set date range and click "Apply Filter"
3. View three sections:

### Section 1: Summary Cards (Top)
```
┌──────────────┬──────────────┬──────────────┬──────────────┐
│ Total Sales  │ Total Cost   │   Discount   │  Net Profit  │
│              │              │    Given     │              │
│  ₹ 10,000    │  ₹ 6,000     │  ₹ 500       │  ₹ 4,000     │
└──────────────┴──────────────┴──────────────┴──────────────┘
```

### Section 2: Profit by Item
```
┌─────────────────────────────────────────────────────────┐
│ Item Name  │ Units  │ Cost  │ Selling │ Profit   │      │
│            │ Sold   │ Price │ Price   │ per Unit │ Total│
├─────────────────────────────────────────────────────────┤
│ LUX Soap   │  50    │ Rs 30 │ Rs 37   │ Rs 7     │ Rs 350│
│ Dettol     │  100   │ Rs 40 │ Rs 45   │ Rs 5     │ Rs 500│
│ ...        │ ...    │ ...   │ ...     │ ...      │ ...  │
└─────────────────────────────────────────────────────────┘
```

### Section 3: Profit by Invoice
```
┌──────────────────────────────────────────────────┐
│Invoice│  Date  │ Sales  │ Cost  │ Profit │ Margin│
├──────────────────────────────────────────────────┤
│ #101  │ 15/11  │ 1,850  │ 1,500 │  350   │ 18.92%│
│ #102  │ 16/11  │ 2,000  │ 1,200 │  800   │ 40.00%│
└──────────────────────────────────────────────────┘
```

## Key Metrics Explained

| Metric | Formula | Meaning |
|--------|---------|---------|
| **Cost Price** | - | Amount paid to supplier per unit |
| **MRP** | - | Maximum Retail Price (selling price before discount) |
| **Discount** | Fixed ₹ amount | Discount given per unit |
| **Selling Price** | MRP - Discount | Final price customer pays |
| **Profit/Unit** | Selling Price - Cost Price | Earnings per unit sold |
| **Total Profit** | Profit/Unit × Qty | Total earnings from item |
| **Profit Margin %** | (Profit ÷ Revenue) × 100 | Profit as percentage of sales |

## Workflow Steps

### Step 1: Create Purchase Invoice
1. Go to **New Purchase Invoice**
2. Select supplier
3. For each item:
   - Enter Description (e.g., "LUX Soap")
   - Enter HSN/SAC
   - Enter Quantity
   - Enter **Cost Price** (what you paid)
   - Enter **MRP** (what customer should pay)
   - Enter **Discount** (fixed amount off MRP)
4. Click "Save Purchase Invoice"

### Step 2: Create Sale Invoice
1. Go to **New Sale Invoice**
2. Select customer
3. For each item:
   - Select from inventory
   - MRP and Discount auto-populate
   - Selling Price auto-calculates
   - Enter quantity to sell
4. Click "Save Sale Invoice"

### Step 3: View Profit Report
1. Go to **Profit Report** menu
2. (Optional) Select date range
3. Click "Apply Filter"
4. View profit metrics by item and invoice
5. Click "Print Report" to print

## Tips & Best Practices

✅ **DO:**
- Update discount consistently for similar items
- Use same MRP for same item across purchases
- Review profit report monthly
- Adjust discount strategy based on profit margins

❌ **DON'T:**
- Enter negative discount (use it as negative discount if needed)
- Leave MRP as 0 (won't calculate profit correctly)
- Create invoice with selling price > MRP
- Use profit report data without checking inventory sync

## Support Information

For issues or questions:
1. Check that inventory has items with qty > 0
2. Ensure dates are in correct format (YYYY-MM-DD)
3. Verify supplier/customer are created before invoicing
4. Check that cost price, MRP, discount are positive numbers
