from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.http import HttpResponse

from .forms import StaffCreationForm, StaffUpdateForm, IncidentForm
from .models import Incident, Notification, AuditLog

User = get_user_model()



@login_required
def dashboard(request):
    if request.user.role == 'MANAGER':
        unread_count = Notification.objects.filter(
            recipient=request.user,
            is_read=False
        ).count()

        return render(request, 'accounts/dashboard.html', {
            'unread_count': unread_count
        })

    return redirect('staff_dashboard')



@login_required
def staff_list(request):
    if request.user.role != 'MANAGER':
        return redirect('dashboard')

    search_query = request.GET.get('search', '')
    staff_members = User.objects.filter(role='STAFF')

    if search_query:
        from django.db.models import Q

        staff_members = staff_members.filter(
            Q(username__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query)
        )

    return render(request, 'accounts/staff_list.html', {
        'staff_members': staff_members,
        'search_query': search_query
    })



@login_required
def add_staff(request):
    if request.user.role != 'MANAGER':
        return redirect('dashboard')

    if request.method == 'POST':
        form = StaffCreationForm(request.POST)

        if form.is_valid():
            staff = form.save()

            # Create Audit Log
            AuditLog.objects.create(
                user=request.user,
                action=f"Added a new staff member: {staff.username}"
            )

            return redirect('staff_list')
    else:
        form = StaffCreationForm()

    return render(request, 'accounts/add_staff.html', {
        'form': form
    })



@login_required
def edit_staff(request, user_id):
    if request.user.role != 'MANAGER':
        return redirect('dashboard')

    staff = User.objects.filter(
        id=user_id,
        role='STAFF'
    ).first()

    if staff is None:
        return redirect('staff_list')

    if request.method == 'POST':
        form = StaffUpdateForm(request.POST, instance=staff)

        if form.is_valid():
            form.save()

            # Create Audit Log
            AuditLog.objects.create(
                user=request.user,
                action=f"Edited staff member: {staff.username}"
            )

            return redirect('staff_list')
    else:
        form = StaffUpdateForm(instance=staff)

    return render(request, 'accounts/edit_staff.html', {
        'form': form,
        'staff': staff
    })



@login_required
def delete_staff(request, user_id):
    if request.user.role != 'MANAGER':
        return redirect('dashboard')

    if request.method == 'POST':
        staff = User.objects.filter(
            id=user_id,
            role='STAFF'
        ).first()

        if staff:
            staff_name = staff.username

            # Create Audit Log before deleting staff
            AuditLog.objects.create(
                user=request.user,
                action=f"Deleted staff member: {staff_name}"
            )

            staff.delete()

    return redirect('staff_list')


def user_login(request):
    if request.user.is_authenticated:
        if request.user.role == 'MANAGER':
            return redirect('dashboard')
        return redirect('staff_dashboard')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)

            if user.role == 'MANAGER':
                return redirect('dashboard')
            else:
                return redirect('staff_dashboard')

        return render(request, 'accounts/login.html', {
            'error': 'Invalid username or password'
        })

    return render(request, 'accounts/login.html')


@login_required
def staff_dashboard(request):
    if request.user.role != 'STAFF':
        return redirect('dashboard')

    return render(request, 'accounts/staff_dashboard.html')


@login_required
def profile(request):
    return render(request, 'accounts/profile.html')


@login_required
def change_password(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)

        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            return redirect('profile')
    else:
        form = PasswordChangeForm(request.user)

    return render(request, 'accounts/change_password.html', {
        'form': form
    })


@login_required
def user_logout(request):
    if request.method == 'POST':
        logout(request)
        return redirect('login')

    return redirect('dashboard')


@login_required
def add_incident(request):
    if request.user.role != 'STAFF':
        return redirect('dashboard')

    if request.method == 'POST':
        form = IncidentForm(request.POST)

        if form.is_valid():
            incident = form.save(commit=False)
            incident.reported_by = request.user
            incident.save()

            # Create Audit Log
            AuditLog.objects.create(
                user=request.user,
                action=f"Reported a new incident: {incident.title}"
            )

            # Send Notification to Managers
            managers = User.objects.filter(role='MANAGER')

            for manager in managers:
                message = f"New incident reported: {incident.title}"

                if incident.severity in ['HIGH', 'CRITICAL']:
                    message = f"URGENT: {incident.severity} incident reported: {incident.title}"

                Notification.objects.create(
                    recipient=manager,
                    message=message
                )

            return redirect('staff_dashboard')

    else:
        form = IncidentForm()

    return render(request, 'accounts/add_incident.html', {
        'form': form
    })



@login_required
def incident_list(request):
    if request.user.role != 'MANAGER':
        return redirect('staff_dashboard')

    incidents = Incident.objects.all().order_by('-created_at')

    search_query = request.GET.get('search', '')
    severity_filter = request.GET.get('severity', '')
    status_filter = request.GET.get('status', '')

    if search_query:
        incidents = incidents.filter(
            title__icontains=search_query
        )

    if severity_filter:
        incidents = incidents.filter(
            severity=severity_filter
        )

    if status_filter:
        incidents = incidents.filter(
            status=status_filter
        )

    return render(request, 'accounts/incident_list.html', {
        'incidents': incidents
    })


@login_required
def update_incident_status(request, incident_id):
    if request.user.role != 'MANAGER':
        return redirect('staff_dashboard')

    incident = Incident.objects.get(id=incident_id)

    if request.method == 'POST':
        new_status = request.POST.get('status')
        valid_statuses = dict(Incident.STATUS_CHOICES)

        if new_status in valid_statuses:
            incident.status = new_status
            incident.save()
            AuditLog.objects.create(
                user=request.user,
                action=f"Updated incident status: {incident.title} to {incident.status}"
)

    return redirect('incident_list')
@login_required
def edit_incident(request, incident_id):
    if request.user.role != 'MANAGER':
        return redirect('staff_dashboard')

    incident = Incident.objects.get(id=incident_id)

    if request.method == 'POST':
        form = IncidentForm(request.POST, instance=incident)

        if form.is_valid():
            form.save()
            return redirect('incident_list')
    else:
        form = IncidentForm(instance=incident)

    return render(request, 'accounts/edit_incident.html', {
        'form': form,
        'incident': incident
    })
@login_required
def delete_incident(request, incident_id):
    if request.user.role != 'MANAGER':
        return redirect('staff_dashboard')

    incident = Incident.objects.filter(id=incident_id).first()

    if request.method == 'POST' and incident:
        incident.delete()

    return redirect('incident_list')
@login_required
def security_monitoring(request):
    if request.user.role != 'MANAGER':
        return redirect('staff_dashboard')

    total_incidents = Incident.objects.count()
    pending_incidents = Incident.objects.filter(status='PENDING').count()
    in_progress_incidents = Incident.objects.filter(status='IN_PROGRESS').count()
    resolved_incidents = Incident.objects.filter(status='RESOLVED').count()

    high_risk_incidents = Incident.objects.filter(
        severity__in=['HIGH', 'CRITICAL']
    ).count()

    return render(request, 'accounts/security_monitoring.html', {
        'total_incidents': total_incidents,
        'pending_incidents': pending_incidents,
        'in_progress_incidents': in_progress_incidents,
        'resolved_incidents': resolved_incidents,
        'high_risk_incidents': high_risk_incidents,
    })
@login_required
def notification_list(request):
    if request.user.role != 'MANAGER':
        return redirect('staff_dashboard')

    notifications = Notification.objects.filter(
        recipient=request.user
    ).order_by('-created_at')

    return render(request, 'accounts/notification_list.html', {
        'notifications': notifications
    })

@login_required
def mark_notification_read(request, notification_id):
    if request.user.role != 'MANAGER':
        return redirect('staff_dashboard')

    notification = Notification.objects.filter(
        id=notification_id,
        recipient=request.user
    ).first()

    if notification and request.method == 'POST':
        notification.is_read = True
        notification.save()

    return redirect('notification_list')


@login_required
def security_reports(request):
    if request.user.role != 'MANAGER':
        return redirect('staff_dashboard')

    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')

    incidents = Incident.objects.all()

    if start_date:
        incidents = incidents.filter(created_at__date__gte=start_date)

    if end_date:
        incidents = incidents.filter(created_at__date__lte=end_date)

    total_incidents = incidents.count()

    low_count = incidents.filter(severity='LOW').count()
    medium_count = incidents.filter(severity='MEDIUM').count()
    high_count = incidents.filter(severity='HIGH').count()
    critical_count = incidents.filter(severity='CRITICAL').count()

    pending_count = incidents.filter(status='PENDING').count()
    in_progress_count = incidents.filter(status='IN_PROGRESS').count()
    resolved_count = incidents.filter(status='RESOLVED').count()

    return render(request, 'accounts/security_reports.html', {
        'total_incidents': total_incidents,
        'low_count': low_count,
        'medium_count': medium_count,
        'high_count': high_count,
        'critical_count': critical_count,
        'pending_count': pending_count,
        'in_progress_count': in_progress_count,
        'resolved_count': resolved_count,
        'start_date': start_date,
        'end_date': end_date,
    })
@login_required
def download_security_report(request):
    if request.user.role != 'MANAGER':
        return redirect('staff_dashboard')

    incidents = Incident.objects.all()

    response = HttpResponse(content_type='text/plain')
    response['Content-Disposition'] = 'attachment; filename="SecureBiz_Security_Report.txt"'

    response.write("SECUREBIZ SECURITY REPORT\n")
    response.write("=========================\n\n")
    response.write(f"Total Incidents: {incidents.count()}\n\n")

    response.write("SEVERITY-WISE REPORT\n")
    response.write(f"Low: {incidents.filter(severity='LOW').count()}\n")
    response.write(f"Medium: {incidents.filter(severity='MEDIUM').count()}\n")
    response.write(f"High: {incidents.filter(severity='HIGH').count()}\n")
    response.write(f"Critical: {incidents.filter(severity='CRITICAL').count()}\n\n")

    response.write("STATUS-WISE REPORT\n")
    response.write(f"Pending: {incidents.filter(status='PENDING').count()}\n")
    response.write(f"In Progress: {incidents.filter(status='IN_PROGRESS').count()}\n")
    response.write(f"Resolved: {incidents.filter(status='RESOLVED').count()}\n")

    return response
@login_required
def audit_logs(request):
    if request.user.role != 'MANAGER':
        return redirect('staff_dashboard')

    logs = AuditLog.objects.all().order_by('-created_at')

    return render(request, 'accounts/audit_logs.html', {
        'logs': logs
    })










