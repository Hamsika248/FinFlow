from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum


def index(request):
    context = {}
    if request.user.is_authenticated:
        from my_finances.models import Income, Outcome, Balance
        from savings_section.models import SavingsAccount, Deposit, Withdrawal
        from budget_section.models import Budget, Transaction

        # Latest current balance
        last_balance = Balance.objects.filter(
            user=request.user, type=1
        ).order_by('-date').first()

        # Latest savings balance
        last_savings_balance = Balance.objects.filter(
            user=request.user, type=2
        ).order_by('-date').first()

        # Total income (all time)
        total_income = Income.objects.filter(
            user=request.user, repetitive=False
        ).aggregate(total=Sum('value'))['total'] or 0

        # Total outcome (all time)
        total_outcome = Outcome.objects.filter(
            user=request.user, repetitive=False
        ).aggregate(total=Sum('value'))['total'] or 0

        # Savings accounts count + total balance
        savings_accounts = SavingsAccount.objects.filter(user=request.user)
        total_savings = savings_accounts.aggregate(total=Sum('balance'))['total'] or 0

        # Budget count
        budget_count = Budget.objects.filter(user=request.user).count()

        # Recent transactions (last 5)
        recent_transactions = Transaction.objects.filter(
            user=request.user
        ).order_by('-date')[:5]

        # Recent income entries (last 5)
        recent_income = Income.objects.filter(
            user=request.user
        ).order_by('-date')[:5]

        # Recent outcome entries (last 5)
        recent_outcome = Outcome.objects.filter(
            user=request.user
        ).order_by('-date')[:5]

        context = {
            'last_balance': last_balance,
            'last_savings_balance': last_savings_balance,
            'total_income': total_income,
            'total_outcome': total_outcome,
            'total_savings': total_savings,
            'savings_accounts': savings_accounts,
            'budget_count': budget_count,
            'recent_transactions': recent_transactions,
            'recent_income': recent_income,
            'recent_outcome': recent_outcome,
        }

    return render(request, 'website/index.html', context)


def dashboard(request):
    return render(request, 'website/dashboard.html')
