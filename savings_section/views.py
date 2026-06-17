from django.shortcuts import render

import datetime
import json

from django.contrib import messages
from django.db.models import Count, Sum, Prefetch
from django.db.models.functions import Trunc
from django.http import HttpResponseRedirect
from django.utils.decorators import method_decorator
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_protect
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, DetailView, TemplateView
from django.urls import reverse_lazy
from .models import SavingsAccount, Deposit, Withdrawal, SavingsGoal
from .forms import SavingsGoalForm, WithdrawalForm, DepositForm, SavingsAccountForm


@method_decorator(login_required, name='dispatch')
class SavingsAccountListView(ListView):
    model = SavingsAccount
    template_name = 'savings_section/savings_section_list.html'
    paginate_by = 100
    extra_context = {'list_what': 'Savings'}

    def get_queryset(self):
        return SavingsAccount.objects.filter(user=self.request.user).order_by('-id')


@method_decorator(login_required, name='dispatch')
@method_decorator(csrf_protect, name='dispatch')
class SavingsAccountCreateView(CreateView):
    model = SavingsAccount
    form_class = SavingsAccountForm
    template_name = 'savings_section/savings_section_form.html'
    extra_context = {'header': 'Add Savings Account'}

    def form_valid(self, form):
        self.object = form.save(commit=False)
        self.object.user = self.request.user
        self.object.save()
        return HttpResponseRedirect(self.get_success_url())

    def get_success_url(self):
        messages.success(self.request, 'Savings account created successfully!')
        return reverse_lazy('savings_section:savings_list')


@method_decorator(login_required, name='dispatch')
@method_decorator(csrf_protect, name='dispatch')
class SavingsAccountUpdateView(UpdateView):
    model = SavingsAccount
    form_class = SavingsAccountForm
    template_name = 'savings_section/savings_section_form.html'
    extra_context = {'header': 'Update Savings Account'}

    def get_queryset(self):
        return SavingsAccount.objects.filter(user=self.request.user)

    def form_valid(self, form):
        self.object = form.save(commit=False)
        self.object.user = self.request.user
        self.object.save()
        return HttpResponseRedirect(self.get_success_url())

    def get_success_url(self):
        messages.success(self.request, 'Savings account updated successfully!')
        return reverse_lazy('savings_section:savings_list')


@method_decorator(login_required, name='dispatch')
@method_decorator(csrf_protect, name='dispatch')
class SavingsAccountDetailView(DetailView):
    model = SavingsAccount
    template_name = 'savings_section/savings_section_detail.html'
    extra_context = {'detail_what': 'Savings'}

    def get_queryset(self):
        return SavingsAccount.objects.filter(user=self.request.user)


@method_decorator(login_required, name='dispatch')
@method_decorator(csrf_protect, name='dispatch')
class SavingsAccountDeleteView(DeleteView):
    model = SavingsAccount
    template_name = 'savings_section/savings_section_delete.html'
    extra_context = {'delete_what': 'Savings'}

    def get_queryset(self):
        return SavingsAccount.objects.filter(user=self.request.user)

    def get_success_url(self):
        messages.success(self.request, 'Savings account deleted successfully!')
        return reverse_lazy('savings_section:savings_list')


@method_decorator(login_required, name='dispatch')
class SavingsAccountSummaryTiles(TemplateView):
    template_name = 'savings_section/current_period.html'

    def get_context_data(self, *, object_list=None, **kwargs):
        context = super().get_context_data()
        savings_slug = self.kwargs['slug']
        savings_object = SavingsAccount.objects.select_related('user').get(
            slug=savings_slug, user=self.request.user
        )

        context['savings'] = savings_object
        context['savings_name'] = savings_object.name
        context['savings_balance'] = savings_object.balance

        savings_goal_object = None
        try:
            savings_goal_object = SavingsGoal.objects.get(savings=savings_object)
            context['savings_goal'] = savings_goal_object
            context['savings_goal_amount'] = savings_goal_object.amount
        except SavingsGoal.DoesNotExist:
            context['error_message'] = 'No savings goal set for this account. Add one to see progress.'
            context['savings_goal_amount'] = 0

        total_deposits = savings_object.deposit_set.aggregate(total=Sum('amount'))['total'] or 0
        total_withdrawals = savings_object.withdrawal_set.aggregate(total=Sum('amount'))['total'] or 0
        num_savings_account = SavingsAccount.objects.filter(user=self.request.user).count()
        num_savings_goal = SavingsGoal.objects.filter(user=self.request.user).count()
        num_deposits = savings_object.deposit_set.count()
        num_withdrawals = savings_object.withdrawal_set.count()
        current_balance = (savings_object.balance + total_deposits) - total_withdrawals

        if savings_goal_object and savings_goal_object.amount > 0:
            percentage_left = round(current_balance / savings_goal_object.amount * 100, 2)
            percentage_left = min(percentage_left, 100)
        else:
            percentage_left = 0

        deposits = Deposit.objects.filter(savings=savings_object).values('created_at').annotate(
            total_amount=Sum('amount')
        ).order_by('created_at')
        withdrawals = Withdrawal.objects.filter(savings=savings_object).values('created_at').annotate(
            total_amount=Sum('amount')
        ).order_by('created_at')

        labels_deposit, labels_withdrawal, deposit_data, withdrawal_data = [], [], [], []
        for d in deposits:
            labels_deposit.append(d['created_at'].strftime('%d %b'))
            deposit_data.append(float(d['total_amount']))
        for w in withdrawals:
            labels_withdrawal.append(w['created_at'].strftime('%d %b'))
            withdrawal_data.append(float(w['total_amount']))

        num_labels = ['Savings Accounts', 'Deposits', 'Withdrawals', 'Savings Goals']
        num_data = [num_savings_account, num_deposits, num_withdrawals, num_savings_goal]

        context.update({
            'labels_deposit': json.dumps(labels_deposit),
            'labels_withdrawal': json.dumps(labels_withdrawal),
            'num_labels': json.dumps(num_labels),
            'num_data': json.dumps(num_data),
            'deposit_data': json.dumps(deposit_data),
            'withdrawal_data': json.dumps(withdrawal_data),
            'percentage_left': percentage_left,
            'today': datetime.datetime.today(),
            'total_deposits': total_deposits,
            'total_withdrawals': total_withdrawals,
            'total_savings_transactions': num_deposits + num_withdrawals,
            'num_deposits': num_deposits,
            'num_withdrawals': num_withdrawals,
            'current_balance': current_balance,
        })
        return context


# --- DEPOSIT ---

@method_decorator(login_required, name='dispatch')
class DepositListView(ListView):
    model = Deposit
    template_name = 'savings_section/savings_section_list.html'
    paginate_by = 100
    extra_context = {'list_what': 'Deposit'}

    def get_queryset(self):
        return Deposit.objects.filter(user=self.request.user).order_by('-id')


@method_decorator(login_required, name='dispatch')
@method_decorator(csrf_protect, name='dispatch')
class DepositCreateView(CreateView):
    model = Deposit
    form_class = DepositForm
    template_name = 'savings_section/savings_section_form.html'
    extra_context = {'header': 'Add Deposit'}

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        form.fields['savings'].queryset = SavingsAccount.objects.filter(user=self.request.user)
        return form

    def form_valid(self, form):
        self.object = form.save(commit=False)
        self.object.user = self.request.user
        self.object.save()
        return HttpResponseRedirect(self.get_success_url())

    def get_success_url(self):
        messages.success(self.request, 'Deposit created successfully!')
        return reverse_lazy('savings_section:deposits_list')


@method_decorator(login_required, name='dispatch')
@method_decorator(csrf_protect, name='dispatch')
class DepositUpdateView(UpdateView):
    model = Deposit
    form_class = DepositForm
    template_name = 'savings_section/savings_section_form.html'
    extra_context = {'header': 'Update Deposit'}

    def get_queryset(self):
        return Deposit.objects.filter(user=self.request.user)

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        form.fields['savings'].queryset = SavingsAccount.objects.filter(user=self.request.user)
        return form

    def form_valid(self, form):
        self.object = form.save(commit=False)
        self.object.user = self.request.user
        self.object.save()
        return HttpResponseRedirect(self.get_success_url())

    def get_success_url(self):
        messages.success(self.request, 'Deposit updated successfully!')
        return reverse_lazy('savings_section:deposits_list')


@method_decorator(login_required, name='dispatch')
@method_decorator(csrf_protect, name='dispatch')
class DepositDetailView(DetailView):
    model = Deposit
    template_name = 'savings_section/savings_section_detail.html'
    extra_context = {'detail_what': 'Deposit'}

    def get_queryset(self):
        return Deposit.objects.filter(user=self.request.user)


@method_decorator(login_required, name='dispatch')
@method_decorator(csrf_protect, name='dispatch')
class DepositDeleteView(DeleteView):
    model = Deposit
    template_name = 'savings_section/savings_section_delete.html'
    extra_context = {'delete_what': 'Deposit'}

    def get_queryset(self):
        return Deposit.objects.filter(user=self.request.user)

    def get_success_url(self):
        messages.success(self.request, 'Deposit deleted successfully!')
        return reverse_lazy('savings_section:deposits_list')


# --- WITHDRAWAL ---

@method_decorator(login_required, name='dispatch')
class WithdrawalListView(ListView):
    model = Withdrawal
    template_name = 'savings_section/savings_section_list.html'
    paginate_by = 100
    extra_context = {'list_what': 'Withdrawal'}

    def get_queryset(self):
        return Withdrawal.objects.filter(user=self.request.user).order_by('-id')


@method_decorator(login_required, name='dispatch')
@method_decorator(csrf_protect, name='dispatch')
class WithdrawalCreateView(CreateView):
    model = Withdrawal
    form_class = WithdrawalForm
    template_name = 'savings_section/savings_section_form.html'
    extra_context = {'header': 'Add Withdrawal'}

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        form.fields['savings'].queryset = SavingsAccount.objects.filter(user=self.request.user)
        return form

    def form_valid(self, form):
        self.object = form.save(commit=False)
        self.object.user = self.request.user
        self.object.save()
        return HttpResponseRedirect(self.get_success_url())

    def get_success_url(self):
        messages.success(self.request, 'Withdrawal created successfully!')
        return reverse_lazy('savings_section:withdrawals_list')


@method_decorator(login_required, name='dispatch')
@method_decorator(csrf_protect, name='dispatch')
class WithdrawalUpdateView(UpdateView):
    model = Withdrawal
    form_class = WithdrawalForm
    template_name = 'savings_section/savings_section_form.html'
    extra_context = {'header': 'Update Withdrawal'}

    def get_queryset(self):
        return Withdrawal.objects.filter(user=self.request.user)

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        form.fields['savings'].queryset = SavingsAccount.objects.filter(user=self.request.user)
        return form

    def form_valid(self, form):
        self.object = form.save(commit=False)
        self.object.user = self.request.user
        self.object.save()
        return HttpResponseRedirect(self.get_success_url())

    def get_success_url(self):
        messages.success(self.request, 'Withdrawal updated successfully!')
        return reverse_lazy('savings_section:withdrawals_list')


@method_decorator(login_required, name='dispatch')
@method_decorator(csrf_protect, name='dispatch')
class WithdrawalDetailView(DetailView):
    model = Withdrawal
    template_name = 'savings_section/savings_section_detail.html'
    extra_context = {'detail_what': 'Withdrawal'}

    def get_queryset(self):
        return Withdrawal.objects.filter(user=self.request.user)


@method_decorator(login_required, name='dispatch')
@method_decorator(csrf_protect, name='dispatch')
class WithdrawalDeleteView(DeleteView):
    model = Withdrawal
    template_name = 'savings_section/savings_section_delete.html'
    extra_context = {'delete_what': 'Withdrawal'}

    def get_queryset(self):
        return Withdrawal.objects.filter(user=self.request.user)

    def get_success_url(self):
        messages.success(self.request, 'Withdrawal deleted successfully!')
        return reverse_lazy('savings_section:withdrawals_list')


# --- SAVINGS GOAL ---

@method_decorator(login_required, name='dispatch')
class SavingsGoalListView(ListView):
    model = SavingsGoal
    template_name = 'savings_section/savings_section_list.html'
    paginate_by = 100
    extra_context = {'list_what': 'SavingsGoal'}

    def get_queryset(self):
        return SavingsGoal.objects.filter(user=self.request.user).order_by('-id')


@method_decorator(login_required, name='dispatch')
@method_decorator(csrf_protect, name='dispatch')
class SavingsGoalCreateView(CreateView):
    model = SavingsGoal
    form_class = SavingsGoalForm
    template_name = 'savings_section/savings_section_form.html'
    extra_context = {'header': 'Add Savings Goal'}

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        form.fields['savings'].queryset = SavingsAccount.objects.filter(user=self.request.user)
        return form

    def form_valid(self, form):
        self.object = form.save(commit=False)
        self.object.user = self.request.user
        self.object.save()
        return HttpResponseRedirect(self.get_success_url())

    def get_success_url(self):
        messages.success(self.request, 'Savings goal created successfully!')
        return reverse_lazy('savings_section:savings_goals_list')


@method_decorator(login_required, name='dispatch')
@method_decorator(csrf_protect, name='dispatch')
class SavingsGoalUpdateView(UpdateView):
    model = SavingsGoal
    form_class = SavingsGoalForm
    template_name = 'savings_section/savings_section_form.html'
    extra_context = {'header': 'Update Savings Goal'}

    def get_queryset(self):
        return SavingsGoal.objects.filter(user=self.request.user)

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        form.fields['savings'].queryset = SavingsAccount.objects.filter(user=self.request.user)
        return form

    def form_valid(self, form):
        self.object = form.save(commit=False)
        self.object.user = self.request.user
        self.object.save()
        return HttpResponseRedirect(self.get_success_url())

    def get_success_url(self):
        messages.success(self.request, 'Savings goal updated successfully!')
        return reverse_lazy('savings_section:savings_goals_list')


@method_decorator(login_required, name='dispatch')
@method_decorator(csrf_protect, name='dispatch')
class SavingsGoalDetailView(DetailView):
    model = SavingsGoal
    template_name = 'savings_section/savings_section_detail.html'
    extra_context = {'detail_what': 'SavingsGoal'}

    def get_queryset(self):
        return SavingsGoal.objects.filter(user=self.request.user)


@method_decorator(login_required, name='dispatch')
@method_decorator(csrf_protect, name='dispatch')
class SavingsGoalDeleteView(DeleteView):
    model = SavingsGoal
    template_name = 'savings_section/savings_section_delete.html'
    extra_context = {'delete_what': 'SavingsGoal'}

    def get_queryset(self):
        return SavingsGoal.objects.filter(user=self.request.user)

    def get_success_url(self):
        messages.success(self.request, 'Savings goal deleted successfully!')
        return reverse_lazy('savings_section:savings_goals_list')
