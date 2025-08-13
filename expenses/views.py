from django.shortcuts import render
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Expense, Budget
from expenses.forms import ExpenseForm
from django.core.paginator import Paginator
from django.http import HttpResponse
from datetime import datetime
from io import BytesIO
from collections import defaultdict
from matplotlib.pyplot import figure
from matplotlib.colors import TABLEAU_COLORS
from django.db.models.functions import TruncMonth
from django.db.models import Sum
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from django.contrib import messages
from datetime import date
from .forms import CategoryBudgetForm
from .models import CategoryBudget
from decimal import Decimal
from calendar import monthrange
from datetime import date
import calendar
from django.db.models import Sum, Count
from .utils import get_expense_chart
from django.utils.timezone import now
from datetime import timedelta
from .utils import get_expense_chart
from expenses.models import Expense
from django.db.models.functions import TruncMonth, TruncDay
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import base64
import csv
import urllib
import io

@login_required
def dashboard(request):
    expenses = Expense.objects.filter(user=request.user)
    bar_chart = get_expense_chart(expenses, chart_type='bar')

    return render(request, 'expenses/dashboard.html', {
        'bar_chart': bar_chart
    })

@login_required
def bar_chart_page(request):
    expenses = Expense.objects.filter(user=request.user)
    category_totals = (
        expenses.values('category')
        .annotate(total=Sum('amount'))
        .order_by('-total')
    )

    categories = [item['category'] for item in category_totals]
    amounts = [float(item['total']) for item in category_totals]

    return render(request, 'expenses/bar_chart.html', {
        'categories': categories,
        'amounts': amounts,
    })

@login_required
def pie_chart_page(request):
    expenses = Expense.objects.filter(user=request.user)
    category_totals = (
        expenses.values('category')
        .annotate(total=Sum('amount'))
        .order_by('-total')
    )

    categories = [item['category'] for item in category_totals]
    amounts = [float(item['total']) for item in category_totals]

    return render(request, 'expenses/pie_chart.html', {
        'categories': categories,
        'amounts': amounts,
    })


def calculate_spending_streaks(user):
    expenses = (
        Expense.objects.filter(user=user)
        .annotate(day=TruncDay('date'))
        .values('day')
        .annotate(count=Count('id'))
        .order_by('day')
    )

    if not expenses:
        return {
            'active_streak': 0,
            'longest_streak': 0,
            'last_break': 'No data'
        }

    active_dates = set(e['day'] for e in expenses)
    today = date.today()
    streak = 0
    current_day = today
    while current_day in active_dates:
        streak += 1
        current_day -= timedelta(days=1)

    sorted_dates = sorted(active_dates)
    longest = 0
    temp = 1
    for i in range(1, len(sorted_dates)):
        if (sorted_dates[i] - sorted_dates[i - 1]).days == 1:
            temp += 1
        else:
            longest = max(longest, temp)
            temp = 1
    longest = max(longest, temp)

    last_break = 'None'
    for offset in range(1, 30):
        test_day = today - timedelta(days=offset)
        if test_day not in active_dates:
            last_break = test_day.strftime('%d %b %Y')
            break

    return {
        'active_streak': streak,
        'longest_streak': longest,
        'last_break': last_break
    }

#  Daily Spend Chart

def generate_daily_spend_chart(expenses):
    daily_data = (
        expenses
        .annotate(day=TruncDay('date'))
        .values('day')
        .annotate(total=Sum('amount'))
        .order_by('day')
    )

    labels = [entry['day'].strftime('%d %b') for entry in daily_data]
    values = [float(entry['total']) for entry in daily_data]

    plt.figure(figsize=(6, 3))
    plt.bar(labels, values, color='skyblue')
    plt.title('Daily Spending - Last 30 Days')
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()

    buffer = BytesIO()
    plt.savefig(buffer, format='png')
    buffer.seek(0)
    image_base64 = base64.b64encode(buffer.getvalue()).decode()
    plt.close()
    return image_base64

#  AI Analyzer View
@login_required
def ai_analyzer(request):
    user = request.user
    expenses = Expense.objects.filter(user=user)
    total_spent = expenses.aggregate(Sum('amount'))['amount__sum'] or 0

    # Top category
    top_category = (
        expenses.values('category')
        .annotate(total=Sum('amount'))
        .order_by('-total')
        .first()
    )
    top_category_name = top_category['category'] if top_category else 'N/A'
    top_category_amount = top_category['total'] if top_category else 0

    # Avg daily (last 30)
    last_30_days = datetime.today() - timedelta(days=30)
    recent_expenses = expenses.filter(date__gte=last_30_days)
    total_recent = recent_expenses.aggregate(Sum('amount'))['amount__sum'] or 0
    days_count = recent_expenses.dates('date', 'day').count() or 1
    avg_daily = round(total_recent / days_count, 2)

    # Trend msg
    trend_msg = "On Track" if avg_daily < 1000 else "Overspending"

    # Prediction
    today = date.today()
    total_days_this_month = monthrange(today.year, today.month)[1]
    prediction = round(avg_daily * total_days_this_month, 2)

    # Budget
    budget_obj = Budget.objects.filter(user=user).first()
    monthly_limit = budget_obj.monthly_limit if budget_obj else 0

    # Tip
    suggestion = ""
    if top_category_name != 'N/A':
        per_day_limit = round(top_category_amount / days_count, 2)
        suggestion = f"Reduce '{top_category_name}' to ₹{per_day_limit}/day to control overspending."

    # Streaks
    streaks = calculate_spending_streaks(user)

    # Daily Spend Chart
    chart = generate_daily_spend_chart(recent_expenses)

    return render(request, 'expenses/ai_analyzer.html', {
        'total_spent': total_spent,
        'top_category_name': top_category_name,
        'top_category_amount': top_category_amount,
        'avg_daily': avg_daily,
        'trend_msg': trend_msg,
        'prediction': prediction,
        'monthly_limit': monthly_limit,
        'suggestion': suggestion,
        'streaks': streaks,
        'chart': chart
    })

@login_required
def calendar_view(request):
    today = datetime.today()

    month = int(request.GET.get('month', today.month))
    year = int(request.GET.get('year', today.year))

    if month < 1:
        month = 12
        year -= 1
    elif month > 12:
        month = 1
        year += 1

    cal = calendar.Calendar()
    month_calendar = cal.monthdayscalendar(year, month)

    expenses = Expense.objects.filter(user=request.user, date__year=year, date__month=month)

    day_expense_map = defaultdict(list)
    for exp in expenses:
        exp_day = exp.date.day
        day_expense_map[exp_day].append(exp)

    day_total_map = {day: sum(e.amount for e in exps) for day, exps in day_expense_map.items()}

    return render(request, 'expenses/calendar_view.html', {
        'month_calendar': month_calendar,
        'day_expense_map': day_expense_map,
        'day_total_map': day_total_map,
        'month': month,
        'year': year,
    })


@login_required
def category_budget_view(request):
    budgets = CategoryBudget.objects.filter(user=request.user)

    # Total spent per category
    category_spending = (
        Expense.objects.filter(user=request.user)
        .values('category')
        .annotate(total_spent=Sum('amount'))
    )
    spending_dict = {item['category'].lower(): Decimal(item['total_spent']) for item in category_spending}

    progress_data = []
    for budget in budgets:
        cat_key = budget.category.lower()
        spent = spending_dict.get(cat_key, Decimal('0'))
        percent = int((spent / budget.limit) * 100) if budget.limit > 0 else 0

        progress_data.append({
            'category': budget.category,
            'spent': spent,
            'limit': budget.limit,
            'percent': min(percent, 100)
        })

    if request.method == 'POST':
        form = CategoryBudgetForm(request.POST)
        if form.is_valid():
            category = form.cleaned_data['category']
            if CategoryBudget.objects.filter(user=request.user, category=category).exists():
                messages.warning(request, f'Budget already set for category "{category}"')
            else:
                budget = form.save(commit=False)
                budget.user = request.user
                budget.save()
                messages.success(request, 'Category budget set successfully!')
                return redirect('category_budget')
    else:
        form = CategoryBudgetForm()

    return render(request, 'expenses/category_budget.html', {
        'form': form,
        'budgets': budgets,
        'progress_data': progress_data
    })



@login_required
def dashboard(request):
    expenses = Expense.objects.filter(user=request.user)

    #  Monthly total expense
    current_month = date.today().month
    current_year = date.today().year

    monthly_expenses = expenses.filter(
        date__month=current_month,
        date__year=current_year
    )
    
    total = monthly_expenses.aggregate(total_amount=Sum('amount'))['total_amount'] or 0

    #  Get user's budget
    try:
        budget = Budget.objects.get(user=request.user)
    except Budget.DoesNotExist:
        budget = None

    #  Check for budget exceed
    budget_exceeded = False
    if budget and total > budget.monthly_limit:
        budget_exceeded = True

    return render(request, 'expenses/dashboard.html', {
        'expenses': monthly_expenses,
        'total': total,
        'budget': budget,
        'budget_exceeded': budget_exceeded,
    })
@login_required
def pie_chart_view(request):
    expenses = Expense.objects.filter(user=request.user)
    chart = get_expense_chart(expenses)
    return render(request, 'expenses/pie_chart.html', {'chart': chart})


@login_required
def bar_chart_view(request):
    expenses = Expense.objects.filter(user=request.user)
    chart = get_expense_bar_chart(expenses)
    return render(request, 'expenses/bar_chart.html', {'chart': chart})



@login_required
def expense_table_page(request):
    

    expenses = Expense.objects.filter(user=request.user).order_by('-date')

    paginator = Paginator(expenses, 5)  
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'expenses/expense_table_page.html', {
                'expenses': page_obj
    })            
@login_required
def expense_form_page(request):
    if request.method == 'POST':
        form = ExpenseForm(request.POST)
        if form.is_valid():
            expense = form.save(commit=False)
            expense.user = request.user
            expense.save()
            return redirect('dashboard')  
    else:
        form = ExpenseForm()

    return render(request, 'expenses/expense_form_page.html', {'form': form})
#  Pie Chart for Dashboard
def get_expense_chart(expenses):
    category_totals = {}
    for expense in expenses:
        category_totals[expense.category] = category_totals.get(expense.category, 0) + expense.amount

    labels = list(category_totals.keys())
    sizes = list(category_totals.values())
    colors = list(TABLEAU_COLORS.values())[:len(labels)]

    plt.figure(figsize=(4, 4))
    plt.pie(sizes, labels=labels, autopct='%1.1f%%', startangle=140, colors=colors)
    plt.axis('equal')

    buffer = BytesIO()
    plt.savefig(buffer, format='png')
    buffer.seek(0)
    image_base64 = base64.b64encode(buffer.getvalue()).decode()
    plt.close()
    return image_base64


def get_expense_bar_chart(expenses):
    category_totals = {}
    for expense in expenses:
        category_totals[expense.category] = category_totals.get(expense.category, 0) + expense.amount

    labels = list(category_totals.keys())
    values = list(category_totals.values())
    colors = list(TABLEAU_COLORS.values())[:len(labels)]

    plt.figure(figsize=(5, 4))
    plt.bar(labels, values, color=colors)
    plt.title('Expenses by Category')
    plt.xlabel('Category')
    plt.ylabel('Amount')
    plt.tight_layout()

    buffer = BytesIO()
    plt.savefig(buffer, format='png')
    buffer.seek(0)
    image_base64 = base64.b64encode(buffer.getvalue()).decode()
    plt.close()
    return image_base64



#  Dashboard View
@login_required
def dashboard(request):
    form = ExpenseForm()
    expenses = Expense.objects.filter(user=request.user).order_by('-date')

    # Filtering
    category = request.GET.get('category')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')

    if category and category != "All":
        expenses = expenses.filter(category=category)
    if start_date:
        expenses = expenses.filter(date__gte=start_date)
    if end_date:
        expenses = expenses.filter(date__lte=end_date)

    #  Add Expense
    if request.method == 'POST' and 'amount' in request.POST:
        form = ExpenseForm(request.POST)
        if form.is_valid():
            expense = form.save(commit=False)
            expense.user = request.user
            expense.save()
            return redirect('dashboard')
    
    #  Pagination
    paginator = Paginator(expenses, 5)
    page_number = request.GET.get('page')
    expenses_page = paginator.get_page(page_number)

    #  Total & Budget
    total = sum(e.amount for e in expenses)
    budget = Budget.objects.filter(user=request.user).first()

    #  Chart
    pie_chart = get_expense_chart(expenses)
    bar_chart = get_expense_bar_chart(expenses)

    monthly_totals = (
        expenses.annotate(month=TruncMonth('date'))
        .values('month')
        .annotate(total=Sum('amount'))
        .order_by('month')
    )
    labels = [entry['month'].strftime("%b %Y") for entry in monthly_totals]
    data = [float(entry['total']) for entry in monthly_totals]


    #  Profile
    profile = request.user.userprofile
    if request.FILES.get('profile_image'):
        profile.profile_image = request.FILES['profile_image']
        profile.save()

    return render(request, 'expenses/dashboard.html', {
        'form': form,
        'expenses': expenses_page,
        'total': total,
        'budget': budget,
        'chart': pie_chart,
        'bar_chart': bar_chart,
        'data':data,
        'labels':labels,
        'profile': profile,
    })

#  Edit Expense
@login_required
def edit_expense(request,  expense_pk):
    expense = get_object_or_404(Expense, pk=expense_pk, user=request.user)
    if request.method == 'POST':
        form = ExpenseForm(request.POST, instance=expense)
        if form.is_valid():
            form.save()
            return redirect('dashboard')
    else:
        form = ExpenseForm(instance=expense)
    return render(request, 'expenses/edit_expense.html', {'form': form})

#  Delete Expense
@login_required
def delete_expense(request, expense_id):
    expense = get_object_or_404(Expense, id=expense_id, user=request.user)
    expense.delete()
    return redirect('dashboard')

# Set Budget
@login_required
def set_budget(request):
    if request.method == "POST":
        monthly_limit = request.POST.get("monthly_limit")

        # Validate if monthly_limit is not None or empty
        if not monthly_limit:
            messages.error(request, "Monthly limit is required.")
            return redirect('dashboard')

        # Convert to float
        try:
            monthly_limit = float(monthly_limit)
        except ValueError:
            messages.error(request, "Enter a valid number for budget.")
            return redirect('dashboard')

        budget, created = Budget.objects.get_or_create(user=request.user)
        budget.monthly_limit = monthly_limit
        budget.save()

        messages.success(request, "Monthly budget set successfully.")
        return redirect('dashboard')

    return render(request, 'expenses/set_budget.html')


#  Export CSV
@login_required
def export_csv(request):
    expenses = Expense.objects.filter(user=request.user).order_by('-date')

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename=expenses.csv'

    writer = csv.writer(response)
    writer.writerow(['Date', 'Category', 'Description', 'Amount'])

    for expense in expenses:
        writer.writerow([expense.date, expense.category, expense.description, expense.amount])

    return response

# Export PDF
@login_required
def export_pdf(request):
    expenses = Expense.objects.filter(user=request.user).order_by('-date')

    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    p.setFont("Helvetica-Bold", 16)
    p.drawString(200, height - 50, "Expense Report")

    p.setFont("Helvetica-Bold", 12)
    p.drawString(50, height - 80, "Date")
    p.drawString(150, height - 80, "Category")
    p.drawString(300, height - 80, "Description")
    p.drawString(450, height - 80, "Amount (₹)")

    y = height - 100
    p.setFont("Helvetica", 10)

    for exp in expenses:
        if y < 50:
            p.showPage()
            y = height - 50
        p.drawString(50, y, str(exp.date))
        p.drawString(150, y, exp.category)
        p.drawString(300, y, (exp.description[:30] if exp.description else ""))
        p.drawString(450, y, str(exp.amount))
        y -= 20

    p.showPage()
    p.save()

    buffer.seek(0)
    return HttpResponse(buffer, content_type='application/pdf')

    budget = Budget.objects.filter(user=request.user).first()
    total = sum(e.amount for e in expenses)

    percentage_used = 0
    budget_alert = None
    if budget and budget.monthly_limit:
        percentage_used = (total / budget.monthly_limit) * 100

        if percentage_used < 75:
            budget_alert = ('success', ' You\'re within budget!')
        elif percentage_used < 90:
            budget_alert = ('warning', 'You are nearing your budget limit!')
        else:
            budget_alert = ('danger', ' You have exceeded your safe budget limit!')


#  Monthly Summary View
@login_required
def monthly_summary(request):
    expenses = Expense.objects.filter(user=request.user)

    monthly_totals =  list(
        expenses.annotate(month=TruncMonth('date'))
        .values('month')
        .annotate(total=Sum('amount'))
        .order_by('month')
    )

    months = [entry['month'].strftime("%b %Y") for entry in monthly_totals]
    totals = [float(entry['total']) for entry in monthly_totals]

    summary_data = defaultdict(lambda: defaultdict(float))
    for expense in expenses:
             month_year = expense.date.strftime("%B %Y")
             category = expense.category
             summary_data[month_year][expense.category] += float(expense.amount)

    summary_data = dict(sorted(summary_data.items(), key=lambda x: datetime.strptime(x[0], "%B %Y"), reverse=True))
    for month in summary_data:
       summary_data[month] = dict(summary_data[month])
    

    highest_spend = max(totals) if totals else 0
    highest_month = months[totals.index(highest_spend)] if totals else "N/A"
    average_spend = round(sum(totals) / len(totals), 2) if totals else 0

    plt.switch_backend('AGG')
    fig, ax = plt.subplots()
    ax.bar(months, totals, color='coral')
    ax.set_title('Monthly Spending Summary')
    ax.set_xlabel('Month')
    ax.set_ylabel('Total Spent')
    buf = BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format='png')
    buf.seek(0)
    chart_string = base64.b64encode(buf.read()).decode('utf-8')
    chart_uri = urllib.parse.quote(chart_string)
    plt.close()

    return render(request, 'expenses/monthly_summary.html', {
        'monthly_totals': monthly_totals,
        'bar_chart': chart_uri,
        'highest_month': highest_month,
        'highest_spend': highest_spend,
        'average_spend': average_spend,
        'summary_data': summary_data,
               
    })

#  Export Monthly Summary CSV
@login_required
def export_monthly_summary_csv(request):
    expenses = Expense.objects.filter(user=request.user)

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename=monthly_summary.csv'

    writer = csv.writer(response)
    writer.writerow(['Month', 'Category', 'Total Spent'])

    summary_data = defaultdict(lambda: defaultdict(float))
    for expense in expenses:
        month_year = expense.date.strftime("%B %Y")
        summary_data[month_year][expense.category] += float(expense.amount)

    for month, categories in summary_data.items():
        for category, amount in categories.items():
            writer.writerow([month, category, amount])

    return response


#  Export Monthly Summary PDF
@login_required
def export_monthly_summary_pdf(request):
    expenses = Expense.objects.filter(user=request.user)
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    p.setFont("Helvetica-Bold", 16)
    p.drawString(180, height - 50, "Monthly Expense Summary")

    p.setFont("Helvetica-Bold", 12)
    p.drawString(50, height - 80, "Month")
    p.drawString(200, height - 80, "Category")
    p.drawString(400, height - 80, "Total Spent (₹)")

    y = height - 100
    p.setFont("Helvetica", 10)

    summary_data = defaultdict(lambda: defaultdict(float))
    for expense in expenses:
        month_year = expense.date.strftime("%B %Y")
        summary_data[month_year][expense.category] += float(expense.amount)

    for month, categories in summary_data.items():
        for category, amount in categories.items():
            if y < 50:
                p.showPage()
                y = height - 50
            p.drawString(50, y, month)
            p.drawString(200, y, category)
            p.drawString(400, y, f"{amount:.2f}")
            y -= 20

    p.showPage()
    p.save()

    buffer.seek(0)
    return HttpResponse(buffer, content_type='application/pdf')



#  Updated monthly_summary view
@login_required
def monthly_summary(request):
    expenses = Expense.objects.filter(user=request.user)

    monthly_totals = list(
        expenses.annotate(month=TruncMonth('date'))
        .values('month')
        .annotate(total=Sum('amount'))
        .order_by('month')
    )

    months = [entry['month'].strftime("%b %Y") for entry in monthly_totals]
    totals = [float(entry['total']) for entry in monthly_totals]

    summary_data = defaultdict(lambda: defaultdict(float))
    pie_charts = {}

    for expense in expenses:
        month_year = expense.date.strftime("%B %Y")
        category = expense.category
        summary_data[month_year][category] += float(expense.amount)

    #  Create pie charts
    for month, categories in summary_data.items():
        labels = list(categories.keys())
        sizes = list(categories.values())
        colors = list(TABLEAU_COLORS.values())[:len(labels)]

        fig = plt.figure(figsize=(3.5, 3.5))
        plt.pie(sizes, labels=labels, autopct='%1.1f%%', colors=colors, startangle=140)
        plt.title(f'{month} Expense Distribution')
        plt.axis('equal')

        buf = BytesIO()
        plt.tight_layout()
        plt.savefig(buf, format='png')
        buf.seek(0)
        pie_chart_data = base64.b64encode(buf.read()).decode('utf-8')
        pie_charts[month] = pie_chart_data
        plt.close()

    #  Summary calculations
    summary_data = dict(sorted(summary_data.items(), key=lambda x: datetime.strptime(x[0], "%B %Y"), reverse=True))
    for month in summary_data:
        summary_data[month] = dict(summary_data[month])

    highest_spend = max(totals) if totals else 0
    highest_month = months[totals.index(highest_spend)] if totals else "N/A"
    average_spend = round(sum(totals) / len(totals), 2) if totals else 0
    total_spent = round(sum(totals), 2) if totals else 0


    #  Bar Chart
    plt.switch_backend('AGG')
    fig, ax = plt.subplots()
    ax.bar(months, totals, color='coral')
    ax.set_title('Monthly Spending Summary')
    ax.set_xlabel('Month')
    ax.set_ylabel('Total Spent')
    buf = BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format='png')
    buf.seek(0)
    chart_string = base64.b64encode(buf.read()).decode('utf-8')
    chart_uri = urllib.parse.quote(chart_string)
    plt.close()

    return render(request, 'expenses/monthly_summary.html', {
        'monthly_totals': monthly_totals,
        'bar_chart': chart_uri,
        'highest_month': highest_month,
        'highest_spend': highest_spend,
        'average_spend': average_spend,
        'summary_data': summary_data,
        'total_spent': total_spent,
        'pie_charts': pie_charts,  
    })