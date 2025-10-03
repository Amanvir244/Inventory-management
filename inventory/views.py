from django.shortcuts import render, redirect, get_object_or_404
from .forms import InventoryForm, BillingForm
from .models import InventoryItem
from datetime import datetime
from django.http import HttpResponse, JsonResponse
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from decimal import Decimal, ROUND_HALF_UP

# ----------------- INVENTORY -----------------
def inventory_view(request):
    if request.method == "POST" and request.headers.get('x-requested-with') != 'XMLHttpRequest':
        form = InventoryForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("inventory")
    else:
        form = InventoryForm()

    items = InventoryItem.objects.all()
    return render(request, "inventory/inventory.html", {"form": form, "items": items})


# ----------------- AJAX EDIT -----------------
def edit_item_inline(request, item_id):
    if request.method == "POST" and request.headers.get('x-requested-with') == 'XMLHttpRequest':
        try:
            item = get_object_or_404(InventoryItem, id=item_id)
            item.item = request.POST.get("item", item.item)
            item.weight_quantity = request.POST.get("weight_quantity", item.weight_quantity)

            # Convert to Decimal safely
            cost_price = request.POST.get("cost_price", item.cost_price)
            item.cost_price = Decimal(cost_price) if cost_price else item.cost_price

            gst_val = request.POST.get("gst", str(item.gst))
            item.gst = Decimal(gst_val.replace("%", "")) if "%" in gst_val else Decimal(gst_val)

            qty_val = request.POST.get("quantity_in_stock", item.quantity_in_stock)
            item.quantity_in_stock = Decimal(qty_val) if qty_val else item.quantity_in_stock

            date_str = request.POST.get("date_of_bill", "")
            if date_str:
                try:
                    item.date_of_bill = datetime.fromisoformat(date_str).date()
                except Exception:
                    try:
                        item.date_of_bill = datetime.strptime(date_str, "%b. %d, %Y").date()
                    except ValueError:
                        return JsonResponse({"success": False, "error": "Invalid date format. Use YYYY-MM-DD."})

            item.save()
            return JsonResponse({"success": True})
        except Exception as e:
            return JsonResponse({"success": False, "error": str(e)})

    return JsonResponse({"success": False, "error": "Invalid AJAX request"})


# ----------------- AJAX DELETE -----------------
def delete_item(request, item_id):
    if request.method == "POST" and request.headers.get('x-requested-with') == 'XMLHttpRequest':
        try:
            item = get_object_or_404(InventoryItem, id=item_id)
            item.delete()
            return JsonResponse({"success": True})
        except Exception as e:
            return JsonResponse({"success": False, "error": str(e)})
    return JsonResponse({"success": False, "error": "Invalid AJAX request"})


# ----------------- BILLING FORM -----------------
def billing_form(request):
    inventory_items = InventoryItem.objects.all()

    if request.method == "POST":
        form = BillingForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data

            # Convert date to string to store in session
            if data.get('date_of_bill'):
                data['date_of_bill'] = data['date_of_bill'].isoformat()

            # Store numeric fields as strings to avoid JSON serialization issues
            data['selling_price_percent'] = str(request.POST.get('selling_price_percent', '0'))
            data['cost_price'] = str(request.POST.get('cost_price', '0'))
            data['gst'] = str(request.POST.get('gst', '0'))

            request.session['billing_data'] = data
            return redirect('generate_bill')
    else:
        form = BillingForm()

    return render(request, 'inventory/billing_form.html', {
        'form': form,
        'inventory_items': inventory_items
    })


# ----------------- GENERATE BILL + PDF -----------------
def generate_bill(request):
    billing_data = request.session.get('billing_data')
    if not billing_data:
        return redirect('billing_form')

    # Get inventory item
    try:
        item_id = int(billing_data.get('item', 0))
        inventory_item = InventoryItem.objects.get(id=item_id)
    except Exception:
        inventory_item = None

    if not inventory_item:
        return render(request, 'inventory/generate_bill.html', {
            "error": "No inventory item found.",
            "items": InventoryItem.objects.all()
        })

    # Parse values safely
    weight_quantity = Decimal(str(billing_data.get('weight_quantity', '0')))
    selling_price_percent = Decimal(str(billing_data.get('selling_price_percent', '0')))
    cost_price = Decimal(str(billing_data.get('cost_price', '0')))
    gst_percent = Decimal(str(billing_data.get('gst', '0')))
    date_of_bill_str = billing_data.get('date_of_bill', datetime.now().date().isoformat())

    # Convert date string back to date object
    try:
        date_of_bill = datetime.fromisoformat(date_of_bill_str).date()
    except Exception:
        date_of_bill = datetime.now().date()

    # Price calculations
    selling_price = (cost_price + (cost_price * selling_price_percent / Decimal(100))).quantize(Decimal('0.01'))
    total_amount = selling_price * weight_quantity
    taxable_value = total_amount / (1 + gst_percent / Decimal(100)) if gst_percent != 0 else total_amount
    rounded_total = total_amount.quantize(Decimal('1'), rounding=ROUND_HALF_UP)
    gst_amount = rounded_total - taxable_value

    # ----------------- POST ACTIONS -----------------
    if request.method == "POST":
        # 1️⃣ Generate PDF
        if 'save_pdf' in request.POST:
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="bill_{inventory_item.item}_{date_of_bill}.pdf"'

            p = canvas.Canvas(response, pagesize=letter)
            width, height = letter

            # Header
            p.setFont("Helvetica-Bold", 16)
            p.drawCentredString(width / 2, height - 1 * inch, "Invoice / Bill")

            # Bill details
            y = height - 1.5 * inch
            p.setFont("Helvetica", 12)
            p.drawString(1 * inch, y, f"Item: {inventory_item.item}")
            y -= 0.3 * inch
            p.drawString(1 * inch, y, f"Quantity: {weight_quantity}")
            y -= 0.3 * inch
            p.drawString(1 * inch, y, f"Date: {date_of_bill}")
            y -= 0.3 * inch
            p.drawString(1 * inch, y, f"Cost Price: ₹{cost_price:.2f}")
            y -= 0.3 * inch
            p.drawString(1 * inch, y, f"Selling Price %: {selling_price_percent}%")
            y -= 0.3 * inch
            p.drawString(1 * inch, y, f"Selling Price: ₹{selling_price:.2f}")
            y -= 0.3 * inch
            p.drawString(1 * inch, y, f"GST Amount: ₹{gst_amount:.2f}")
            y -= 0.3 * inch
            p.drawString(1 * inch, y, f"Taxable Value: ₹{taxable_value:.2f}")
            y -= 0.3 * inch
            p.drawString(1 * inch, y, f"Total Amount (rounded): ₹{rounded_total:.2f}")

            # Footer
            p.setFont("Helvetica-Oblique", 10)
            p.drawCentredString(width / 2, 0.75 * inch, "Thank you for shopping with us!")

            p.showPage()
            p.save()

            # Reduce stock
            if inventory_item.quantity_in_stock >= weight_quantity and weight_quantity > 0:
                inventory_item.quantity_in_stock -= weight_quantity
                inventory_item.save()

            return response

        # 2️⃣ Save & Go to Inventory
        elif 'save_inventory' in request.POST:
            if inventory_item.quantity_in_stock >= weight_quantity and weight_quantity > 0:
                inventory_item.quantity_in_stock -= weight_quantity
                inventory_item.save()
            return redirect('inventory')

    # ----------------- RENDER BILL PAGE -----------------
    return render(request, 'inventory/generate_bill.html', {
        "inventory_item": inventory_item,
        "items": InventoryItem.objects.all(),
        "weight_quantity": weight_quantity,
        "date_of_bill": date_of_bill,
        "cost_price": cost_price,
        "selling_price_percent": selling_price_percent,
        "selling_price": selling_price,
        "gst_percent": gst_percent,
        "gst_amount": gst_amount,
        "total": rounded_total,
        "taxable_value": taxable_value
    })

    billing_data = request.session.get('billing_data')
    if not billing_data:
        return redirect('billing_form')

    # Get inventory item
    try:
        item_id = int(billing_data.get('item', 0))
        inventory_item = InventoryItem.objects.get(id=item_id)
    except Exception:
        inventory_item = None

    if not inventory_item:
        return render(request, 'inventory/generate_bill.html', {
            "error": "No inventory item found.",
            "items": InventoryItem.objects.all()
        })

    # Parse values safely
    weight_quantity = Decimal(str(billing_data.get('weight_quantity', '0')))
    selling_price_percent = Decimal(str(billing_data.get('selling_price_percent', '0')))
    cost_price = Decimal(str(billing_data.get('cost_price', '0')))
    gst_percent = Decimal(str(billing_data.get('gst', '0')))
    date_of_bill_str = billing_data.get('date_of_bill', datetime.now().date().isoformat())

    # Convert date string back to date object
    try:
        date_of_bill = datetime.fromisoformat(date_of_bill_str).date()
    except Exception:
        date_of_bill = datetime.now().date()

    # Price calculations
    selling_price = (cost_price + (cost_price * selling_price_percent / Decimal(100))).quantize(Decimal('0.01'))
    total_amount = selling_price * weight_quantity
    taxable_value = total_amount / (1 + gst_percent / Decimal(100)) if gst_percent != 0 else total_amount
    rounded_total = total_amount.quantize(Decimal('1'), rounding=ROUND_HALF_UP)
    gst_amount = rounded_total - taxable_value

    # POST → Generate PDF
    if request.method == "POST" and 'save_pdf' in request.POST:
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="bill_{inventory_item.item}_{date_of_bill}.pdf"'

        p = canvas.Canvas(response, pagesize=letter)
        width, height = letter

        # Header
        p.setFont("Helvetica-Bold", 16)
        p.drawCentredString(width / 2, height - 1 * inch, "Invoice / Bill")

        # Bill details
        y = height - 1.5 * inch
        p.setFont("Helvetica", 12)
        p.drawString(1 * inch, y, f"Item: {inventory_item.item}")
        y -= 0.3 * inch
        p.drawString(1 * inch, y, f"Quantity: {weight_quantity}")
        y -= 0.3 * inch
        p.drawString(1 * inch, y, f"Date: {date_of_bill}")
        y -= 0.3 * inch
        p.drawString(1 * inch, y, f"Cost Price: ₹{cost_price:.2f}")
        y -= 0.3 * inch
        p.drawString(1 * inch, y, f"Selling Price %: {selling_price_percent}%")
        y -= 0.3 * inch
        p.drawString(1 * inch, y, f"Selling Price: ₹{selling_price:.2f}")
        y -= 0.3 * inch
        p.drawString(1 * inch, y, f"GST Amount: ₹{gst_amount:.2f}")
        y -= 0.3 * inch
        p.drawString(1 * inch, y, f"Taxable Value: ₹{taxable_value:.2f}")
        y -= 0.3 * inch
        p.drawString(1 * inch, y, f"Total Amount (rounded): ₹{rounded_total:.2f}")

        # Footer
        p.setFont("Helvetica-Oblique", 10)
        p.drawCentredString(width / 2, 0.75 * inch, "Thank you for shopping with us!")

        p.showPage()
        p.save()

        # Reduce stock
        if inventory_item.quantity_in_stock >= weight_quantity and weight_quantity > 0:
            inventory_item.quantity_in_stock -= weight_quantity
            inventory_item.save()

        return response

    return render(request, 'inventory/generate_bill.html', {
        "inventory_item": inventory_item,
        "items": InventoryItem.objects.all(),
        "weight_quantity": weight_quantity,
        "date_of_bill": date_of_bill,
        "cost_price": cost_price,
        "selling_price_percent": selling_price_percent,
        "selling_price": selling_price,
        "gst_percent": gst_percent,
        "gst_amount": gst_amount,
        "total": rounded_total,
        "taxable_value": taxable_value
    })
