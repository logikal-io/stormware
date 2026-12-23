import re
from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass, field

from termcolor import colored


@dataclass(kw_only=True)
class Resource(ABC):
    resource_name: str
    resource_id: str | None = field(default=None, repr=False)

    @staticmethod
    def normalized_name(
        resource_id: str, name: str, resource_id_names: dict[str, str] | None = None,
    ) -> str:
        if resource_id_names is not None and resource_id in resource_id_names:
            return resource_id_names[resource_id].rsplit('.', 1)[-1]

        # Fallback
        name = name.lower()
        name = re.sub('[?!.,]*', '', name)
        name = re.sub(r'[ ()\[\]]+', '-', name)
        name = re.sub('[-]+', '-', name).strip('-')
        return name

    def __str__(self) -> str:
        value = colored('[', 'blue', attrs=['bold'])
        value += colored(self.resource_name, 'yellow')
        if self.resource_id:
            value += colored(' | ', 'blue', attrs=['bold'])
            value += colored(self.resource_id, 'dark_grey')
        value += colored(']', 'blue', attrs=['bold'])
        return value

    @abstractmethod
    def children(self) -> Sequence['Resource']:
        ...
