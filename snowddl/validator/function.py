from snowddl.blueprint import FunctionBlueprint, ViewBlueprint
from snowddl.validator.abc_validator import AbstractValidator


class FunctionValidator(AbstractValidator):
    # evolv patch: a function's depends_on names the views (evolv.7) or other functions
    # (upstream 0.68) its body reads. Nothing else: FunctionResolver orders functions among
    # themselves and ViewDependentFunctionResolver runs after ViewResolver, so an edge to
    # any other type would be accepted and then ordered by luck.
    def get_blueprints(self):
        return self.config.get_blueprints_by_type(FunctionBlueprint)

    def validate_blueprint(self, bp: FunctionBlueprint):
        self._validate_depends_on(bp)

    def _validate_depends_on(self, bp: FunctionBlueprint):
        views = self.config.get_blueprints_by_type(ViewBlueprint)
        functions = self.config.get_blueprints_by_type(FunctionBlueprint)

        for depends_on_name in bp.depends_on:
            if str(depends_on_name) not in views and str(depends_on_name) not in functions:
                raise ValueError(
                    f"Function [{bp.full_name}] depends on [{depends_on_name}], which is neither a view nor a function in config"
                )
