.. module:: bpy.types

.. class:: Node

.. class:: NodeInternal

   .. base-class:: `Node`

.. class:: ShaderNode

   .. base-class:: `NodeInternal`

.. class:: ShaderNodeMath

   .. base-class:: `ShaderNode`

.. class:: NodeFrame

   .. base-class:: `NodeInternal`

.. class:: Light

.. class:: PointLight

   .. base-class:: `Light`

.. class:: Attribute

.. class:: FloatVectorAttribute

   .. base-class:: `Attribute`

.. class:: Constraint

.. class:: TrackToConstraint

   .. base-class:: `Constraint`

.. class:: Nodes

   .. method:: new(type)

      Add a node to this node tree

      :arg type: Type of node to add
      :type type: str
      :return: New node
      :rtype: :class:`Node`

   .. method:: remove(node)

      :type node: :class:`Node`

.. class:: BlendDataLights

   .. method:: new(name, type)

      :type name: str
      :type type: str
      :rtype: :class:`Light`

.. class:: AttributeGroupMesh

   .. method:: new(name, type, domain)

      :type name: str
      :type type: str
      :type domain: str
      :rtype: :class:`Attribute`

.. class:: ObjectConstraints

   .. method:: new(type)

      :type type: str
      :rtype: :class:`Constraint`

.. class:: PoseBoneConstraints

   .. method:: new(type)

      :type type: str
      :rtype: :class:`Constraint`

.. class:: BlendDataMeshes

   .. method:: new(name)

      :type name: str
