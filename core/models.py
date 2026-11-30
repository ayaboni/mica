from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.auth.signals import user_logged_in
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.functions import Lower
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

ACCOUNT_STATUS = [
    ("active", "Active"),
    ("inactive", "Inactive"),
    ("graduated", "Graduated"),
]

STATUS_REASONS = [
    ("not_enrolled", "Not enrolled this semester"),
    ("dropped", "Dropped out"),
    ("transferred", "Transferred"),
    ("graduated", "Graduated"),
    ("other", "Other"),
    ("self_deactivated", "Deactivated by the student"),
]

VERIFICATION_STATUS = [
    ("verified", "Verified"),
    ("unverified", "Unverified"),
    ("rejected", "Rejected"),
]

SERVICES = [
    ("information", "Information"),
    ("counseling", "Counseling"),
    ("testing", "Testing"),
    ("referral", "Referral"),
]

COURSE_GROUPS = [
    ("College of Arts, Sciences, and Education", [
        ("BAMASSCOM", "Mass Communication"),
        ("BAPOLSCI", "Political Science"),
        ("BAPSY", "Psychology"),
        ("BECED", "Early Childhood Education"),
        ("BEED", "Elementary Education"),
        ("BSED", "Secondary Education"),
        ("BPED", "Physical Education"),
        ("BSNED", "Special Needs Education"),
    ]),
    ("College of Computer Studies", [
        ("BSCS-DS", "Computer Science (Data Science)"),
        ("BSIT", "Information Technology (Game Development)"),
        ("BSLIS", "Library and Information Science"),
    ]),
    ("College of Engineering and Architecture", [
        ("BSARCH", "Architecture"),
        ("BSCE", "Civil Engineering"),
        ("BSCPE", "Computer Engineering"),
        ("BSEE", "Electrical Engineering"),
        ("BSECE", "Electronics and Communications Engineering"),
        ("BSIE", "Industrial Engineering"),
        ("BSME", "Mechanical Engineering"),
    ]),
    ("College of Business Administration and Accountancy", [
        ("BSA", "Accountancy"),
        ("BSBA", "Business Administration"),
        ("BSENT", "Entrepreneurship"),
        ("BSMGT", "Management"),
    ]),
    ("Medical and Allied Health Sciences", [
        ("BSN", "Nursing"),
        ("DENT", "Dentistry"),
        ("MD", "Medicine"),
        ("BSMEDTECH", "Medical Technology"),
        ("BSOT", "Occupational Therapy"),
        ("BSPT", "Physical Therapy"),
        ("BSPHARM", "Pharmacy"),
        ("BSRT", "Radiologic Technology"),
        ("BSRESP", "Respiratory Therapy"),
    ]),
    ("College of International Tourism and Hospitality Management", [
        ("BSHRM", "Hotel and Restaurant Management"),
        ("BSTM", "Tourism Management"),
    ]),
    ("College of Criminology", [
        ("BSCRIM", "Criminology"),
    ]),
    ("College of Aviation", [
        ("BSAMT", "Aircraft Maintenance Technology"),
        ("BSAVE", "Aviation Electronics Technology"),
    ]),
    ("College of Maritime Education", [
        ("BSMARE", "Marine Engineering"),
        ("BSMARTR", "Marine Transportation"),
        ("BSNAME", "Naval Architecture and Marine Engineering"),
    ]),
]
COURSES = [course for _college, items in COURSE_GROUPS for course in items]

YEAR_LEVELS = [
    ("1", "1st Year"), ("2", "2nd Year"), ("3", "3rd Year"),
    ("4", "4th Year"), ("5", "5th Year"),
]

CHAT_THEMES = [
    ("mix", "Original"), ("love", "Love"), ("acads", "Acads"), ("food", "Food"),
    ("cats", "Cats"), ("dogs", "Dogs"), ("flowers", "Flowers"),
]


# --- Helpers ---
def _person_label(user):
    return (user.get_full_name() or user.username)[:150]


# --- Courses ---
class College(models.Model):
    name = models.CharField(max_length=150, unique=True)
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["sort_order", "name"]

    def __str__(self):
        return self.name


class Course(models.Model):
    college = models.ForeignKey(College, on_delete=models.PROTECT, related_name="courses")
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=150)
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["sort_order", "name"]

    def __str__(self):
        return "%s - %s" % (self.code, self.name)


# --- Students ---
class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    student_number = models.CharField(max_length=50, blank=True)
    course = models.CharField(max_length=50, blank=True)
    year_level = models.CharField(max_length=10, blank=True)
    nickname = models.CharField(max_length=50, blank=True, null=True)
    birthday = models.DateField(null=True, blank=True)
    contact_number = models.CharField(max_length=20, blank=True, null=True)
    emergency_contact_name = models.CharField(max_length=100, blank=True, null=True)
    emergency_contact_number = models.CharField(max_length=20, blank=True, null=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    guidance_notifications = models.BooleanField(default=True)
    appointment_notifications = models.BooleanField(default=True)
    mood_notifications = models.BooleanField(default=False)
    mood_reminder_time = models.TimeField(default='20:00')
    sound_notifications = models.BooleanField(default=True)
    firebase_uid = models.CharField(max_length=128, unique=True, null=True, blank=True)
    needs_profile_setup = models.BooleanField(default=False)
    email_verified_at = models.DateTimeField(null=True, blank=True)
    consent_given_at = models.DateTimeField(null=True, blank=True)
    consent_version = models.CharField(max_length=10, blank=True)
    share_assessment_with_guidance = models.BooleanField(default=False)
    share_mica_topics = models.BooleanField(default=False)
    has_seen_tutorial = models.BooleanField(default=False)
    has_seen_mood_tutorial = models.BooleanField(default=False)
    account_status = models.CharField(max_length=10, choices=ACCOUNT_STATUS, default='active', db_index=True)
    status_reason = models.CharField(max_length=20, choices=STATUS_REASONS, blank=True)
    status_changed_at = models.DateTimeField(null=True, blank=True)
    self_deactivated = models.BooleanField(default=False)
    affirmations_seeded = models.BooleanField(default=False)
    goal_reward_shown_at = models.DateTimeField(null=True, blank=True)
    dark_mode = models.BooleanField(default=False)
    chat_theme = models.CharField(max_length=10, choices=CHAT_THEMES, default='mix')
    verification_status = models.CharField(max_length=10, choices=VERIFICATION_STATUS,
                                           default='verified', db_index=True)
    verified_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    verified_at = models.DateTimeField(null=True, blank=True)
    registered_code = models.ForeignKey('RegistrationCode', null=True, blank=True,
                                        on_delete=models.SET_NULL, related_name='registrants')

    class Meta:
        constraints = [
            models.UniqueConstraint(
                Lower('student_number'),
                condition=~models.Q(student_number='') & ~models.Q(verification_status='rejected'),
                name='unique_student_number_ci',
            ),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.course} ({self.year_level})"


class AssessmentResponse(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='assessment')
    conditions = models.JSONField(default=list, blank=True)
    conditions_other = models.CharField(max_length=255, blank=True)
    responses = models.JSONField(default=dict, blank=True)
    sought_help_before = models.BooleanField(null=True, blank=True)
    has_support_system = models.BooleanField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    skipped = models.BooleanField(default=False)


class AssessmentHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='assessment_history')
    conditions = models.JSONField(default=list, blank=True)
    conditions_other = models.CharField(max_length=255, blank=True)
    responses = models.JSONField(default=dict, blank=True)
    sought_help_before = models.BooleanField(null=True, blank=True)
    has_support_system = models.BooleanField(null=True, blank=True)
    taken_at = models.DateTimeField()

    class Meta:
        ordering = ['-taken_at']


# --- Mood entry and exercises ---
class MoodEntry(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='mood_entries')
    date = models.DateField(default=timezone.localdate)
    mood = models.CharField(max_length=50)
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'date')
        ordering = ['-date']


class BreatheSession(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='breathe_sessions')
    duration_seconds = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']


class ExerciseSession(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='exercise_sessions')
    exercise = models.CharField(max_length=30)
    duration_seconds = models.PositiveIntegerField(default=0)
    count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['exercise', 'created_at'])]


class Affirmation(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='affirmations')
    text = models.CharField(max_length=140)
    is_favorite = models.BooleanField(default=False)
    is_custom = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'id']


class Quest(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='quests')
    text = models.CharField(max_length=80)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'id']


class DailyQuest(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='daily_quests')
    date = models.DateField()
    text = models.CharField(max_length=80)
    is_custom = models.BooleanField(default=False)
    done = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['id']
        constraints = [models.UniqueConstraint(fields=['user', 'date', 'text'], name='uniq_daily_quest')]
        indexes = [models.Index(fields=['date'])]


class DailyGoalPoint(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='goal_points')
    date = models.DateField(db_index=True)
    key = models.CharField(max_length=40)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['user', 'date', 'key'], name='uniq_goal_point')]


# --- AI chat and notifications ---
class ChatConversation(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='conversations')
    title = models.CharField(max_length=100, default="New Chat")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    topics = models.JSONField(default=list, blank=True)
    topics_updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-updated_at']


class ChatMessage(models.Model):
    conversation = models.ForeignKey(ChatConversation, on_delete=models.CASCADE, related_name='messages')
    sender = models.CharField(max_length=10, choices=[('user', 'User'), ('bot', 'Bot')])
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']


class Notification(models.Model):
    KIND_CHOICES = [('chat', 'Chat'), ('appointment', 'Appointment')]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    message = models.CharField(max_length=255)
    link = models.CharField(max_length=255, blank=True)
    kind = models.CharField(max_length=20, choices=KIND_CHOICES, default='chat')
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


# --- Staff ---
class StaffSubclass(models.Model):
    name = models.CharField(max_length=60, unique=True)
    description = models.CharField(max_length=200, blank=True)

    view_students = models.BooleanField(default=True)
    chat_students = models.BooleanField(default=True)
    schedule_services = models.JSONField(default=list, blank=True)
    write_note_services = models.JSONField(default=list, blank=True)
    read_note_services = models.JSONField(default=list, blank=True)
    notes_need_review = models.BooleanField(default=False)
    review_notes = models.BooleanField(default=False)
    flag_students = models.BooleanField(default=True)
    referrals = models.BooleanField(default=True)
    take_cases = models.BooleanField(default=False)
    resolve_flags = models.BooleanField(default=False)
    view_assessments = models.BooleanField(default=False)
    archive_students = models.BooleanField(default=False)
    export_records = models.BooleanField(default=False)
    generate_codes = models.BooleanField(default=False)
    verify_students = models.BooleanField(default=False)
    clear_avatars = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class StaffProfile(models.Model):
    ROLE_CHOICES = [
        ('counselor', 'Registered Guidance Counselor'),
        ('psychometrician', 'Psychometrician'),
        ('associate', 'Guidance Associate'),
        ('other', 'Guidance Staff'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='staff_profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='counselor')
    license_number = models.CharField(max_length=50, blank=True)
    subclass = models.ForeignKey(StaffSubclass, null=True, blank=True, on_delete=models.PROTECT, related_name='members')
    has_seen_tutorial = models.BooleanField(default=False)
    must_complete_setup = models.BooleanField(default=False)

    @property
    def role_label(self):
        return self.subclass.name if self.subclass_id else self.get_role_display()

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.role_label})"


# --- Guidance ---
class GuidanceThread(models.Model):
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='guidance_threads')
    counselor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_threads')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    history_start_id = models.PositiveBigIntegerField(default=0)
    grace_notice_ack = models.BooleanField(default=False)

    class Meta:
        ordering = ['-updated_at']


class GuidanceMessage(models.Model):
    thread = models.ForeignKey(GuidanceThread, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    hidden_for_student = models.BooleanField(default=False)

    class Meta:
        ordering = ['created_at']


class Appointment(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('declined', 'Declined'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    thread = models.ForeignKey(GuidanceThread, on_delete=models.CASCADE, related_name='appointments')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='appointments')
    counselor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='counselor_appointments')
    scheduled_time = models.DateTimeField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    service = models.CharField(max_length=20, choices=SERVICES, default='counseling')
    reminded_24h = models.BooleanField(default=False)
    reminded_1h = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['scheduled_time']


class CounselorNote(models.Model):
    thread = models.ForeignKey(GuidanceThread, on_delete=models.CASCADE, related_name='notes')
    counselor = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class StudentNote(models.Model):
    REFERRAL_STATUSES = [('pending', 'Pending'), ('accepted', 'Accepted'), ('declined', 'Declined')]

    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='staff_notes')
    author = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='written_student_notes')
    topic = models.TextField(blank=True)
    realizations = models.TextField(blank=True)
    service = models.CharField(max_length=20, choices=SERVICES, default='counseling')
    service_delivered = models.BooleanField(default=True)
    is_private = models.BooleanField(default=False)
    session_date = models.DateField(default=timezone.localdate)
    needs_review = models.BooleanField(default=False)
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_student_notes')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    referred_to = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name='referral_notes_received')
    referred_to_external = models.CharField(max_length=120, blank=True)
    referral_seen = models.BooleanField(default=False)
    referral_status = models.CharField(max_length=10, choices=REFERRAL_STATUSES, default='pending')
    referral_responded_at = models.DateTimeField(null=True, blank=True)
    referral_decline_reason = models.CharField(max_length=200, blank=True)
    referral_response_seen = models.BooleanField(default=True)
    student_informed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-session_date', '-created_at']


class StudentFlag(models.Model):
    STATUS_CHOICES = [('new', 'New'), ('review', 'In Review'), ('resolved', 'Resolved')]

    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='flags')
    flagged_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='flags_raised')
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='flags_assigned')
    reason = models.TextField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='new')
    is_panic = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']


class Activity(models.Model):
    title = models.CharField(max_length=150)
    service = models.CharField(max_length=20, choices=SERVICES, default='information')
    date = models.DateField(default=timezone.localdate)
    audience = models.CharField(max_length=150, blank=True)
    attendee_count = models.PositiveIntegerField(default=0)
    created_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='logged_activities')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-created_at']


# --- Registration and enrollment ---
class RegistrationCode(models.Model):
    KIND_CHOICES = [("single", "Single-use"), ("shared", "Shared term code")]
    AUDIENCE_CHOICES = [("student", "Student"), ("staff", "Staff")]

    code = models.CharField(max_length=24, unique=True)
    kind = models.CharField(max_length=10, choices=KIND_CHOICES, default="single", db_index=True)
    audience = models.CharField(max_length=7, choices=AUDIENCE_CHOICES, default="student", db_index=True)
    subclass = models.ForeignKey(StaffSubclass, null=True, blank=True, on_delete=models.SET_NULL,
                                 related_name="+")
    label = models.CharField(max_length=80, blank=True)
    batch = models.CharField(max_length=32, blank=True, db_index=True)
    max_uses = models.PositiveIntegerField(default=1)
    use_count = models.PositiveIntegerField(default=0)
    created_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='registration_codes')
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    used_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    revoked_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='+')

    class Meta:
        ordering = ['-created_at']

    @property
    def uses_left(self):
        return max(0, self.max_uses - self.use_count)

    def __str__(self):
        return self.code


class EnrolledStudent(models.Model):
    student_number = models.CharField(max_length=50)
    last_name = models.CharField(max_length=150)
    first_name = models.CharField(max_length=150, blank=True)
    course = models.CharField(max_length=50, blank=True)
    year_level = models.CharField(max_length=10, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(Lower('student_number'), name='unique_enrolled_number_ci'),
        ]

    def __str__(self):
        return "%s (%s)" % (self.student_number, self.last_name)


class Semester(models.Model):
    name = models.CharField(max_length=80, unique=True)
    start_date = models.DateField()
    end_date = models.DateField()

    class Meta:
        ordering = ['-start_date']

    def clean(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError("The end date can't be before the start date.")

    def __str__(self):
        return self.name


# --- Sign-in and security ---
class LoginThrottle(models.Model):
    username_key = models.CharField(max_length=150, unique=True)
    failed_count = models.PositiveSmallIntegerField(default=0)
    last_failed_at = models.DateTimeField(null=True, blank=True)
    locked_until = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.username_key} ({self.failed_count} failed)"


class LoginVerification(models.Model):
    METHOD_CHOICES = [('password', 'Password'), ('google', 'Google')]
    PURPOSE_CHOICES = [('login', 'Sign-in'), ('password_change', 'Password change'), ('email_change', 'Email change')]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='login_verifications')
    purpose = models.CharField(max_length=20, choices=PURPOSE_CHOICES, default='login')
    code_hash = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    remember_me = models.BooleanField(default=False)
    method = models.CharField(max_length=10, choices=METHOD_CHOICES, default='password')
    request_ip = models.GenericIPAddressField(null=True, blank=True)

    def __str__(self):
        return f"{self.user} ({self.method}) {self.created_at:%Y-%m-%d %H:%M}"


class PasswordResetRequest(models.Model):
    email_key = models.CharField(max_length=254, db_index=True)
    ip = models.GenericIPAddressField(null=True, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.email_key} @ {self.created_at:%Y-%m-%d %H:%M}"


class SignInFailure(models.Model):
    REASONS = [("password", "Wrong password"), ("code", "Wrong e-mail code"),
               ("totp", "Wrong authenticator code")]

    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.CASCADE, related_name="sign_in_failures")
    reason = models.CharField(max_length=10, choices=REASONS)
    ip = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]


class SignInLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sign_ins')
    ip = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class TotpDevice(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="totp_device")
    secret_enc = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    last_used_step = models.BigIntegerField(default=0)

    def __str__(self):
        return f"{self.user} ({'on' if self.confirmed_at else 'not confirmed'})"


class RecoveryCode(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="recovery_codes")
    code_hash = models.CharField(max_length=64, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    used_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.user} ({'used' if self.used_at else 'unused'})"


# --- Logs and admin ---
class AccessLog(models.Model):
    staff = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='access_logs')
    student = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                                related_name='access_logs_received')
    student_label = models.CharField(max_length=150, blank=True)
    action = models.CharField(max_length=30)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if self.student_id and not self.student_label:
            self.student_label = _person_label(self.student)
        super().save(*args, **kwargs)


class StudentStatusLog(models.Model):
    student = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                                related_name='status_history')
    student_label = models.CharField(max_length=150, blank=True)
    changed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='status_changes_made')
    old_status = models.CharField(max_length=10)
    new_status = models.CharField(max_length=10)
    reason = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    note = models.CharField(max_length=200, blank=True)
    exit_interview_done = models.BooleanField(default=False)
    evaluation_done = models.BooleanField(default=False)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if self.student_id and not self.student_label:
            self.student_label = _person_label(self.student)
        super().save(*args, **kwargs)


class AuditEvent(models.Model):
    actor = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='audit_events')
    event = models.CharField(max_length=40)
    detail = models.CharField(max_length=300, blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class DataRequest(models.Model):
    TYPES = [
        ("access", "Access to their data"),
        ("correction", "Correction"),
        ("erasure", "Erasure"),
        ("other", "Other"),
    ]
    STATUSES = [("open", "Open"), ("done", "Done"), ("declined", "Declined")]

    student_name = models.CharField(max_length=150)
    student_number = models.CharField(max_length=30, blank=True)
    student = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                on_delete=models.SET_NULL, related_name="+")
    student_username = models.CharField(max_length=150, blank=True)
    request_type = models.CharField(max_length=12, choices=TYPES)
    request_detail = models.CharField(max_length=120, blank=True)
    status = models.CharField(max_length=10, choices=STATUSES, default="open")
    received_on = models.DateField()
    note = models.CharField(max_length=300, blank=True)
    outcome = models.CharField(max_length=300, blank=True)
    logged_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                  on_delete=models.SET_NULL, related_name="+")
    handled_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-received_on", "-id"]


class ConsoleNotification(models.Model):
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='console_notifications'
    )
    kind = models.CharField(max_length=30)
    text = models.CharField(max_length=200)
    section = models.CharField(max_length=30, blank=True)
    student_ref = models.PositiveIntegerField(null=True, blank=True)
    ref_id = models.PositiveIntegerField(null=True, blank=True)
    urgent = models.BooleanField(default=False)
    dedupe_key = models.CharField(max_length=80, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)
    dismissed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at', '-id']
        indexes = [models.Index(fields=['recipient', 'read_at'])]
        constraints = [
            models.UniqueConstraint(
                fields=['recipient', 'dedupe_key'],
                condition=~models.Q(dedupe_key=''),
                name='uniq_console_notification_dedupe',
            )
        ]

    def __str__(self):
        return f'{self.recipient_id}: {self.text}'


class SiteSettings(models.Model):
    platform_name = models.CharField(max_length=80, default="MICA")
    institution_name = models.CharField(max_length=120, blank=True)
    support_email = models.EmailField(blank=True)
    registration_open = models.BooleanField(default=True)
    hotlines = models.JSONField(default=list, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    maintenance_on = models.BooleanField(default=False)
    maintenance_message = models.CharField(max_length=300, blank=True, default="")

    @classmethod
    def get(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


# --- Signals ---
@receiver(post_save, sender=User)
def ensure_staff_profile(sender, instance, **kwargs):
    if instance.is_staff and not instance.is_superuser:
        StaffProfile.objects.get_or_create(user=instance, defaults={'role': 'other'})


@receiver(user_logged_in)
def _record_sign_in(sender, request, user, **kwargs):
    from .net import client_ip
    try:
        SignInLog.objects.create(user=user, ip=client_ip(request) if request else None)
    except Exception:
        pass