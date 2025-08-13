from django.urls import path
from . import views
from .views import export_csv
from .views import export_pdf
from .views import monthly_summary




urlpatterns = [
    path("dashboard/", views.dashboard, name="dashboard"),
   #path('add/', views.add_expense, name='add_expense'),
    path('edit/<int:expense_pk>/', views.edit_expense, name='edit_expense'),
    path('delete/<int:expense_id>/', views.delete_expense, name='delete_expense'),
    path('set-budget/', views.set_budget, name='set_budget'),
    path('export/csv/', views.export_csv, name='export_csv'),
    path('export/pdf/', views.export_pdf, name='export_pdf'),
    path('monthly-summary/', views.monthly_summary, name='monthly_summary'),
    path('pie-chart/', views.pie_chart_view, name='pie_chart'),
    path('bar-chart/', views.bar_chart_view, name='bar_chart'),
    path('add-expense/', views.expense_form_page, name='expense_form_page'),
    path('expense-table/', views.expense_table_page, name='expense_table_page'),
    path('monthly-summary/export/csv/', views.export_monthly_summary_csv, name='export_monthly_summary_csv'),
    path('monthly-summary/export/pdf/', views.export_monthly_summary_pdf, name='export_monthly_summary_pdf'),
    path('category-budget/', views.category_budget_view, name='category_budget'),
    path('calendar/', views.calendar_view, name='calendar_view'),
    path('ai-analyzer/', views.ai_analyzer, name='ai_analyzer'),

]
    