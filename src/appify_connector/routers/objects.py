from fastapi import APIRouter, Depends, HTTPException, Path, Query

from ..appify.client import AppifyClient
from ..deps import AuthContext, get_appify_client, get_current_session
from ..models.objects import (
    FieldDescription,
    ObjectDescription,
    ObjectSummary,
    PicklistOption,
)

router = APIRouter(prefix="/api/v1/objects", tags=["objects"])


@router.get("", response_model=list[ObjectSummary])
async def list_objects(
    sor: str | None = Query(default=None, description="SOR short name (defaults to 'flex')"),
    ctx: AuthContext = Depends(get_current_session),
    appify: AppifyClient = Depends(get_appify_client),
) -> list[ObjectSummary]:
    raw = await appify.list_objects(ctx.session, sor=sor)
    return [
        ObjectSummary(
            name=obj.native_api_name,
            label=obj.label,
            sor=obj.sor,
            flex_name=obj.flex_name,
            id=obj.id,
        )
        for obj in raw
    ]


@router.get("/{native_api_name}", response_model=ObjectDescription)
async def describe_object(
    native_api_name: str = Path(..., min_length=1, description="e.g. jcpay_student"),
    ctx: AuthContext = Depends(get_current_session),
    appify: AppifyClient = Depends(get_appify_client),
) -> ObjectDescription:
    obj, fields = await appify.describe_object(ctx.session, native_api_name)
    pk = next((f.native_api_name for f in fields if f.is_primary_key), None)
    return ObjectDescription(
        name=obj.native_api_name,
        label=obj.label,
        sor=obj.sor,
        flex_name=obj.flex_name,
        id=obj.id,
        primary_key=pk,
        fields=[
            FieldDescription(
                id=f.id,
                name=f.native_api_name,
                label=f.field_label,
                type=f.field_type,
                is_primary_key=f.is_primary_key,
                is_required=f.is_mandatory,
                is_read_only=f.is_read_only,
                is_creatable=f.is_creatable,
                is_updatable=f.is_updatable,
                is_rich_text=f.is_enable_rich_text,
                relationship=f.relationship_name,
                related_object_id=(f.related_object or {}).get("id"),
                is_picklist=(f.field_type or "").lower() == "picklist",
            )
            for f in fields
        ],
    )


@router.get("/{native_api_name}/fields/{field_name}/values", response_model=list[PicklistOption])
async def field_values(
    native_api_name: str = Path(..., min_length=1, description="e.g. jcpay_class"),
    field_name: str = Path(..., min_length=1, description="picklist field native api name"),
    ctx: AuthContext = Depends(get_current_session),
    appify: AppifyClient = Depends(get_appify_client),
) -> list[PicklistOption]:
    """List-of-values for a picklist field. Resolves the field id from the object
    describe, then fetches its options. Returns [] for a non-picklist field."""
    _obj, fields = await appify.describe_object(ctx.session, native_api_name)
    field = next((f for f in fields if f.native_api_name == field_name), None)
    if field is None:
        raise HTTPException(status_code=404, detail=f"Field '{field_name}' not found on '{native_api_name}'")
    if (field.field_type or "").lower() != "picklist":
        return []
    opts = await appify.fetch_field_picklist_options(ctx.session, field.id)
    return [
        PicklistOption(value=o.value, label=o.display_label, position=o.position)
        for o in opts
    ]
