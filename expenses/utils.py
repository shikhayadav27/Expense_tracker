import matplotlib.pyplot as plt
from io import BytesIO
import base64

def get_expense_chart(expenses, chart_type='bar'):
    category_totals = {}
    for expense in expenses:
        category = expense.category
        category_totals[category] = category_totals.get(category, 0) + expense.amount

    categories = list(category_totals.keys())
    amounts = list(category_totals.values())

    plt.switch_backend('AGG')
    plt.figure(figsize=(6, 4))

    if chart_type == 'bar':
        plt.bar(categories, amounts)
        plt.title('Expenses by Category')

    plt.tight_layout()

    buffer = BytesIO()
    plt.savefig(buffer, format='png')
    buffer.seek(0)
    image_png = buffer.getvalue()
    graph = base64.b64encode(image_png).decode('utf-8')
    buffer.close()
    return graph
