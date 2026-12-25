def format_inr(amount: float) -> str:
    """₹ with Indian digit grouping: 125000 -> ₹1,25,000; 1250.5 -> ₹1,250.50."""
    sign = "-" if amount < 0 else ""
    paise = round(abs(amount) * 100)
    rupees, paise = divmod(paise, 100)
    digits = str(rupees)
    if len(digits) > 3:
        head, tail = digits[:-3], digits[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        digits = ",".join(groups) + "," + tail
    shown = f"{sign}₹{digits}"
    if paise:
        shown += f".{paise:02d}"
    return shown
