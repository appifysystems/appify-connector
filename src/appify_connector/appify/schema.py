from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

NullableBool = Annotated[bool, BeforeValidator(lambda v: bool(v) if v is not None else False)]


class RawObject(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    id: str
    sor: str
    label: str
    native_api_name: str = Field(alias="nativeApiName")
    flex_name: str = Field(alias="name")


class RawField(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    id: str
    field_type: str = Field(alias="fieldType")
    field_label: str | None = Field(default=None, alias="fieldLabel")
    native_api_name: str | None = Field(default=None, alias="nativeApiName")
    is_primary_key: NullableBool = Field(default=False, alias="isPrimaryKey")
    is_mandatory: NullableBool = Field(default=False, alias="isMandatory")
    is_read_only: NullableBool = Field(default=False, alias="isReadOnly")
    is_creatable: NullableBool = Field(default=False, alias="isCreatable")
    is_updatable: NullableBool = Field(default=False, alias="isUpdatable")
    is_enable_rich_text: NullableBool = Field(default=False, alias="isEnableRichText")
    relationship_name: str | None = Field(default=None, alias="relationshipName")
    related_object: dict | None = Field(default=None, alias="relatedObject")
    controlling_field: dict | None = Field(default=None, alias="controllingField")


class RawPicklistOption(BaseModel):
    """One option from /fetchFieldPicklistOptions/{fieldId}. Upstream returns the
    stored value (picklistValue) and a display label (picklistLabel, sometimes only
    under the misspelled 'picklistsLabel'), plus an ordering position."""
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    id: str | None = None
    value: str | None = Field(default=None, alias="picklistValue")
    # picklistLabel is a translatable object ({"string": "..."}); picklistsLabel is
    # the plain string. `display_label` coalesces to the best human-readable label.
    label_obj: dict | None = Field(default=None, alias="picklistLabel")
    label_alt: str | None = Field(default=None, alias="picklistsLabel")
    position: int | None = None

    @property
    def display_label(self) -> str | None:
        if self.label_alt:
            return self.label_alt
        if isinstance(self.label_obj, dict):
            return self.label_obj.get("string")
        return None


class RawSor(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    id: str
    short_name: str | None = Field(default=None, alias="shortName")
    name: str | None = None
