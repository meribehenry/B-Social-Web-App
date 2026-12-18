from core.pagination import DynamicCursorPagination
from rest_framework.exceptions import ValidationError



class ReportCursorPagination(DynamicCursorPagination):
    page_size = 10
    max_page_size = 30
    ordering = "-date_created"
    ordering_fields = ["date_created", "handled_at"]


    def get_ordering(self, request, queryset, view):
        ordering_param = request.query_params.get('ordering', self.ordering)
        cursor = request.query_params.get('cursor')

        if ordering_param and cursor:
            raise ValidationError({
                "error":"Cannot change ordering while paginating. Drop cursor to change ordering"
            })
        field_name = ordering_param.lstrip('-')
       
        if field_name not in self.ordering_fields:
            raise ValidationError({
                "ordering": f"Invalid ordering. Allowed fields: {self.ordering_fields}. Use '-' for DESC, e.g. '-date_created'"
            })
       
        return (ordering_param,)