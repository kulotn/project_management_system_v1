from django import template

register = template.Library()

@register.filter
def dict_get(dictionary, key):
    return dictionary.get(key)

@register.filter
def dict_get_submission(submissions_qs, phase_id):
    return submissions_qs.filter(phase_id=phase_id).first()

@register.filter
def dict_get_submission_phase(submissions_qs, phase_id):
    # For usage in marks_summary: get a submission by phase_id from a queryset
    return submissions_qs.filter(phase_id=phase_id).first()

@register.simple_tag
def get_mark(dictionary, student_id, criteria_id):
    key = f"{student_id}_{criteria_id}"
    return dictionary.get(key, '')
@register.simple_tag
def get_total_score(marks_lookup, sub_id, student_id):
    key = f"{sub_id}_{student_id}"
    return marks_lookup.get(key, '-')
